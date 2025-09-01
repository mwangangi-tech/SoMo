import os
import uuid
import tempfile
import traceback
import requests
import ffmpeg
import speech_recognition as sr
from pydub import AudioSegment
import yt_dlp as youtube_dl
import google.generativeai as genai
from datetime import timedelta

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.utils import timezone
from django.contrib import messages
from django.http import JsonResponse

from .models import MediaSource, MediaSummary
from accounts.models import FeatureUsage


# ==========================
# Gemini API Setup
# ==========================
try:
    genai.configure(api_key=settings.GEMINI_API_KEY)
    available_models = [m.name for m in genai.list_models()]
    print("Available Gemini models:", available_models)

    if 'models/gemini-pro' in available_models:
        MODEL_NAME = 'models/gemini-pro'
    elif 'gemini-pro' in available_models:
        MODEL_NAME = 'gemini-pro'
    else:
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                MODEL_NAME = m.name
                break
        else:
            MODEL_NAME = None
except Exception as e:
    print(f"Gemini API configuration error: {e}")
    MODEL_NAME = None


def get_gemini_model():
    if MODEL_NAME:
        return genai.GenerativeModel(MODEL_NAME)
    raise Exception("No suitable Gemini model found")


# ==========================
# Main Summarizer View
# ==========================
@login_required
def media_summarizer(request):
    usage, _ = FeatureUsage.objects.get_or_create(
        user=request.user,
        feature="media_summarizer",
        start_time=timezone.now(),
        defaults={"start_time": timezone.now()},
    )

    if request.method == "POST":
        source_type = request.POST.get("source_type")
        url = request.POST.get("url", "")
        media_file = request.FILES.get("media_file")

        if source_type in ["youtube", "spotify"] and not url:
            messages.error(request, "Please provide a URL for YouTube or Spotify content.")
            return render(request, "media_processing/summarizer.html")

        if source_type == "upload" and not media_file:
            messages.error(request, "Please upload a file.")
            return render(request, "media_processing/summarizer.html")

        media_source = MediaSource.objects.create(
            user=request.user,
            source_type=source_type,
            url=url if source_type != "upload" else None,
            media_file=media_file if source_type == "upload" else None,
        )

        try:
            # Route to processor
            if source_type == "youtube":
                result = process_youtube_video(url)
            elif source_type == "spotify":
                result = process_spotify_content(url)
            else:
                result = process_uploaded_file(media_file)

            if result["success"]:
                try:
                    model = get_gemini_model()
                    prompt = f"""
                    Summarize the following media transcript:
                    {result['transcript']}

                    Provide:
                    1. A concise overall summary (2-3 paragraphs).
                    2. 5-7 key bullet points of the most important information.
                    """
                    response = model.generate_content(prompt)
                    summary_text = response.text

                    sections = summary_text.split("\n\n")
                    overall_summary = sections[0] if sections else ""
                    key_points = [
                        s.strip()
                        for s in sections[1:]
                        if s.strip().startswith(("*", "-", "1", "2", "3"))
                    ]

                    media_summary = MediaSummary.objects.create(
                        user=request.user,
                        media_source=media_source,
                        title=result.get("title", "Untitled"),
                        summary=overall_summary,
                        key_points=key_points,
                        duration=result.get("duration"),  # timedelta or None
                    )

                    usage.end_time = timezone.now()
                    usage.duration = usage.end_time - usage.start_time
                    usage.save()

                    return render(
                        request,
                        "media_processing/summarizer.html",
                        {"media_summary": media_summary, "key_points": key_points},
                    )
                except Exception as e:
                    # Fallback: transcript only
                    media_summary = MediaSummary.objects.create(
                        user=request.user,
                        media_source=media_source,
                        title=result.get("title", "Untitled"),
                        summary=f"Transcript: {result['transcript'][:500]}...",
                        key_points=["Gemini API unavailable. Transcript saved."],
                        duration=result.get("duration"),
                    )
                    messages.warning(
                        request,
                        f"AI summary unavailable, transcript saved. Error: {str(e)}",
                    )
                    return render(
                        request,
                        "media_processing/summarizer.html",
                        {"media_summary": media_summary, "key_points": ["Transcript saved."]},
                    )
            else:
                messages.error(request, result["error"])
        except Exception as e:
            messages.error(request, f"Error processing media: {str(e)}")
            print(traceback.format_exc())

    return render(request, "media_processing/summarizer.html")


# ==========================
# Processors
# ==========================
def process_youtube_video(url):
    try:
        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": os.path.join(tempfile.gettempdir(), "%(id)s.%(ext)s"),
            "postprocessors": [
                {"key": "FFmpegExtractAudio", "preferredcodec": "wav", "preferredquality": "192"}
            ],
            "quiet": True,
            "noplaylist": True,
        }
        with youtube_dl.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            audio_file = ydl.prepare_filename(info).replace(".webm", ".wav").replace(".m4a", ".wav")
            transcript = transcribe_audio(audio_file)

        if os.path.exists(audio_file):
            os.remove(audio_file)

        duration_seconds = info.get("duration")
        duration = timedelta(seconds=duration_seconds) if duration_seconds else None

        return {
            "success": True,
            "transcript": transcript,
            "title": info.get("title"),
            "duration": duration,
        }
    except Exception as e:
        return {"success": False, "error": f"YouTube error: {str(e)}"}


def process_spotify_content(url):
    try:
        auth_url = "https://accounts.spotify.com/api/token"
        auth_resp = requests.post(
            auth_url,
            data={"grant_type": "client_credentials"},
            auth=(settings.SPOTIFY_CLIENT_ID, settings.SPOTIFY_CLIENT_SECRET),
        )
        access_token = auth_resp.json().get("access_token")
        headers = {"Authorization": f"Bearer {access_token}"}

        if "track" in url:
            track_id = url.split("track/")[-1].split("?")[0]
            track_info = requests.get(f"https://api.spotify.com/v1/tracks/{track_id}", headers=headers).json()

            title = f"{track_info['name']} - {track_info['artists'][0]['name']}"
            transcript = (
                f"Track: {track_info['name']} by {track_info['artists'][0]['name']}.\n"
                f"Album: {track_info['album']['name']}.\n"
                f"Released: {track_info['album']['release_date']}."
            )

            # Spotify gives duration in milliseconds
            duration_ms = track_info.get("duration_ms")
            duration = timedelta(milliseconds=duration_ms) if duration_ms else None

            return {"success": True, "transcript": transcript, "title": title, "duration": duration}
        else:
            return {"success": False, "error": "Provide a Spotify track URL."}
    except Exception as e:
        return {"success": False, "error": f"Spotify error: {str(e)}"}


def process_uploaded_file(media_file):
    try:
        file_ext = os.path.splitext(media_file.name)[1].lower()
        temp_dir = tempfile.gettempdir()
        file_path = os.path.join(temp_dir, f"{uuid.uuid4()}{file_ext}")

        with open(file_path, "wb+") as dest:
            for chunk in media_file.chunks():
                dest.write(chunk)

        if file_ext in [".mp4", ".mov", ".avi", ".mkv", ".webm"]:
            audio_path = os.path.join(temp_dir, f"{uuid.uuid4()}.wav")
            ffmpeg.input(file_path).output(audio_path, format="wav", acodec="pcm_s16le", ac=1, ar="16000").run(
                quiet=True, overwrite_output=True
            )
            transcript = transcribe_audio(audio_path)
            duration = None  # optional: extract via ffmpeg.probe
        elif file_ext in [".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac"]:
            transcript = transcribe_audio(file_path)
            duration = None
        else:
            return {"success": False, "error": f"Unsupported file: {file_ext}"}

        return {"success": True, "transcript": transcript, "title": media_file.name, "duration": duration}
    except Exception as e:
        return {"success": False, "error": f"Upload error: {str(e)}"}


# ==========================
# Audio Transcription
# ==========================
def transcribe_audio(audio_path):
    recognizer = sr.Recognizer()
    audio = AudioSegment.from_file(audio_path)
    transcript = ""

    if len(audio) > 60000:
        chunks = make_chunks(audio, 60000)
        for i, chunk in enumerate(chunks):
            chunk_name = os.path.join(tempfile.gettempdir(), f"chunk{i}.wav")
            chunk.export(chunk_name, format="wav")
            with sr.AudioFile(chunk_name) as source:
                audio_data = recognizer.record(source)
                try:
                    transcript += recognizer.recognize_google(audio_data) + " "
                except sr.UnknownValueError:
                    transcript += "[Unrecognizable audio] "
            os.remove(chunk_name)
    else:
        with sr.AudioFile(audio_path) as source:
            audio_data = recognizer.record(source)
            try:
                transcript = recognizer.recognize_google(audio_data)
            except sr.UnknownValueError:
                transcript = "[Audio not transcribable]"
    return transcript


def make_chunks(audio, chunk_length):
    return [audio[i:i + chunk_length] for i in range(0, len(audio), chunk_length)]


# ==========================
# Delete Views
# ==========================
@login_required
def delete_media_summary(request, summary_id):
    if request.method == "POST":
        summary = get_object_or_404(MediaSummary, id=summary_id, user=request.user)
        summary.soft_delete()
        return JsonResponse({"success": True})
    return JsonResponse({"success": False, "error": "Invalid request"})


@login_required
def delete_media_source(request, source_id):
    if request.method == "POST":
        source = get_object_or_404(MediaSource, id=source_id, user=request.user)
        source.soft_delete()
        return JsonResponse({"success": True})
    return JsonResponse({"success": False, "error": "Invalid request"})
