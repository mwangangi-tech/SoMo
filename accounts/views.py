from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db import models
from datetime import timedelta
from .forms import CustomUserCreationForm, LoginForm, CustomUserChangeForm
from .models import CustomUser, UserActivity, FeatureUsage
from text_processing.models import TextSummary, AIHumanization
from media_processing.models import MediaSummary
from document_editor.models import Document
import user_agents

def signup(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            login(request, user)
            
            # Track user activity
            user_agent_string = request.META.get('HTTP_USER_AGENT', '')
            ip_address = request.META.get('REMOTE_ADDR', '')
            
            UserActivity.objects.create(
                user=user,
                session_key=request.session.session_key,
                ip_address=ip_address,
                user_agent=user_agent_string
            )
            
            messages.success(request, 'Account created successfully!')
            return redirect('dashboard')
    else:
        form = CustomUserCreationForm()
    return render(request, 'accounts/signup.html', {'form': form})

def user_login(request):
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                login(request, user)
                user.is_online = True
                user.save()
                
                # Track user activity
                user_agent_string = request.META.get('HTTP_USER_AGENT', '')
                ip_address = request.META.get('REMOTE_ADDR', '')
                
                UserActivity.objects.create(
                    user=user,
                    session_key=request.session.session_key,
                    ip_address=ip_address,
                    user_agent=user_agent_string
                )
                
                messages.success(request, f'Welcome back, {user.username}!')
                return redirect('dashboard')
            else:
                messages.error(request, 'Invalid username or password.')
    else:
        form = LoginForm()
    return render(request, 'accounts/login.html', {'form': form})

@login_required
def user_logout(request):
    # Update user activity
    user_activity = UserActivity.objects.filter(
        user=request.user, 
        session_key=request.session.session_key,
        logout_time__isnull=True
    ).first()
    
    if user_activity:
        user_activity.logout_time = timezone.now()
        user_activity.save()
    
    request.user.is_online = False
    request.user.save()
    
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('home')

@login_required
def profile(request):
    if request.method == 'POST':
        form = CustomUserChangeForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')
    else:
        form = CustomUserChangeForm(instance=request.user)
    
    # Get user activity statistics instead of chat messages
    recent_activities = UserActivity.objects.filter(user=request.user).order_by('-login_time')[:5]
    feature_usage = FeatureUsage.objects.filter(user=request.user).order_by('-start_time')[:5]
    
    return render(request, 'accounts/profile.html', {
        'form': form,
        'recent_activities': recent_activities,
        'feature_usage': feature_usage
    })

@login_required
def toggle_theme(request):
    current_theme = request.session.get('theme', 'light')
    new_theme = 'dark' if current_theme == 'light' else 'light'
    request.session['theme'] = new_theme
    
    # Update user preference if logged in
    if request.user.is_authenticated:
        request.user.theme_preference = new_theme
        request.user.save()
    
    return redirect(request.META.get('HTTP_REFERER', 'dashboard'))

@login_required
def dashboard(request):
    # Get counts for dashboard
    text_summaries_count = TextSummary.objects.filter(user=request.user).count()
    ai_humanizations_count = AIHumanization.objects.filter(user=request.user).count()
    media_summaries_count = MediaSummary.objects.filter(user=request.user).count()
    documents_count = Document.objects.filter(user=request.user).count()
    
    # Create sample recent activities
    recent_activities = [
        {'icon': 'file-alt', 'title': 'Created text summary', 'timestamp': timezone.now() - timedelta(hours=2)},
        {'icon': 'robot', 'title': 'Processed AI humanization', 'timestamp': timezone.now() - timedelta(days=1)},
        {'icon': 'video', 'title': 'Processed media content', 'timestamp': timezone.now() - timedelta(days=2)},
        {'icon': 'edit', 'title': 'Edited document', 'timestamp': timezone.now() - timedelta(days=3)},
    ]
    
    return render(request, 'dashboard.html', {
        'text_summaries_count': text_summaries_count,
        'ai_humanizations_count': ai_humanizations_count,
        'media_summaries_count': media_summaries_count,
        'documents_count': documents_count,
        'recent_activities': recent_activities
    })