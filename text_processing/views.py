import google.generativeai as genai
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.utils import timezone
from django.contrib import messages
from django.http import JsonResponse
from .models import TextSummary, AIHumanization
from accounts.models import FeatureUsage

# Configure Gemini API
genai.configure(api_key=settings.GEMINI_API_KEY)

@login_required
def text_summarizer(request):
    # Track feature usage
    usage, created = FeatureUsage.objects.get_or_create(
        user=request.user,
        feature='text_summarizer',
        start_time=timezone.now(),
        defaults={'start_time': timezone.now()}
    )
    
    if request.method == 'POST':
        original_text = request.POST.get('original_text', '')
        summary_ratio = float(request.POST.get('summary_ratio', 0.3))
        
        if original_text:
            # Use Gemini API for summarization
            model = genai.GenerativeModel('gemini-2.5-flash')
            
            # Improved prompt for better summarization
            prompt = f"""
            Create a concise summary of the following text. The summary should be approximately {summary_ratio*100}% of the original length.
            
            Focus on:
            1. Identifying the main ideas and key points
            2. Removing redundant information and examples
            3. Preserving the core meaning and essential information
            4. Maintaining clarity and coherence
            
            Do NOT expand on the content or add new information. Only summarize what is present in the text.
            
            Text to summarize:
            {original_text}
            """
            
            try:
                response = model.generate_content(prompt)
                summarized_text = response.text
                
                # Calculate word count and ratio
                original_word_count = len(original_text.split())
                summarized_word_count = len(summarized_text.split())
                actual_ratio = summarized_word_count / original_word_count if original_word_count > 0 else 0
                
                # Save to database
                summary = TextSummary.objects.create(
                    user=request.user,
                    original_text=original_text,
                    summarized_text=summarized_text,
                    word_count=original_word_count,
                    summary_ratio=actual_ratio
                )
                
                # Update feature usage end time
                usage.end_time = timezone.now()
                usage.duration = usage.end_time - usage.start_time
                usage.save()
                
                return render(request, 'text_processing/summarizer.html', {
                    'original_text': original_text,
                    'summarized_text': summarized_text,
                    'summary': summary
                })
                
            except Exception as e:
                messages.error(request, f"Error generating summary: {str(e)}")
    
    return render(request, 'text_processing/summarizer.html')

@login_required
def ai_humanizer(request):
    # Track feature usage
    usage, created = FeatureUsage.objects.get_or_create(
        user=request.user,
        feature='ai_humanizer',
        start_time=timezone.now(),
        defaults={'start_time': timezone.now()}
    )
    
    if request.method == 'POST':
        ai_text = request.POST.get('ai_text', '')
        
        if ai_text:
            # Use Gemini API for humanization
            model = genai.GenerativeModel('gemini-2.5-flash')
            
            
            prompt = f"""
            Rewrite the following AI-generated text to make it sound more human, natural, and engaging.
            Keep the core meaning and information but improve the flow, style, and readability.
            
            Text to humanize:
            {ai_text}
            """
            
            try:
                response = model.generate_content(prompt)
                humanized_text = response.text
                
                # Save to database
                humanization = AIHumanization.objects.create(
                    user=request.user,
                    ai_text=ai_text,
                    humanized_text=humanized_text
                )
                
                # Update feature usage end time
                usage.end_time = timezone.now()
                usage.duration = usage.end_time - usage.start_time
                usage.save()
                
                return render(request, 'text_processing/humanizer.html', {
                    'ai_text': ai_text,
                    'humanized_text': humanized_text,
                    'humanization': humanization
                })
                
            except Exception as e:
                messages.error(request, f"Error humanizing text: {str(e)}")
    
    return render(request, 'text_processing/humanizer.html')

@login_required
def delete_text_summary(request, summary_id):
    if request.method == 'POST':
        summary = get_object_or_404(TextSummary, id=summary_id, user=request.user)
        summary.soft_delete()
        return JsonResponse({'success': True})
    return JsonResponse({'success': False, 'error': 'Invalid request'})

@login_required
def delete_ai_humanization(request, humanization_id):
    if request.method == 'POST':
        humanization = get_object_or_404(AIHumanization, id=humanization_id, user=request.user)
        humanization.soft_delete()
        return JsonResponse({'success': True})
    return JsonResponse({'success': False, 'error': 'Invalid request'})