from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.utils import timezone
from datetime import timedelta
from accounts.models import CustomUser, UserActivity, FeatureUsage
from text_processing.models import TextSummary, AIHumanization
from media_processing.models import MediaSummary
from document_editor.models import Document
from somo_helper.models import HelperQuery
from .models import SystemAnalytics
from django.db import models  
import json
from django.http import JsonResponse
import psutil
import os
from django.conf import settings

def admin_check(user):
    return user.is_superuser

@login_required
@user_passes_test(admin_check)
def admin_dashboard(request):
    # Get basic stats
    total_users = CustomUser.objects.count()
    active_users = CustomUser.objects.filter(is_online=True).count()
    
    # Get feature usage counts
    text_summaries = TextSummary.objects.count()
    ai_humanizations = AIHumanization.objects.count()
    media_summaries = MediaSummary.objects.count()
    documents = Document.objects.count()
    helper_queries = HelperQuery.objects.count()
    
    # Get recent user activities
    recent_activities = UserActivity.objects.select_related('user').order_by('-login_time')[:10]
    
    # Get feature usage statistics
    feature_usage = FeatureUsage.objects.values('feature').annotate(
        total_usage=models.Count('id'),
        total_duration=models.Sum('duration'),
        avg_duration=models.Avg('duration')
    ).order_by('-total_usage')
    
    # Save current analytics snapshot (without chat_messages)
    SystemAnalytics.objects.create(
        total_users=total_users,
        active_users=active_users,
        total_text_summaries=text_summaries,
        total_media_summaries=media_summaries,
        total_documents=documents,
        total_helper_queries=helper_queries
        # Removed: total_chat_messages=0
    )
    
    # Get analytics history for charts (last 30 days)
    thirty_days_ago = timezone.now() - timedelta(days=30)
    analytics_history = SystemAnalytics.objects.filter(
        recorded_at__gte=thirty_days_ago
    ).order_by('recorded_at')
    
    # Prepare data for charts
    dates = [a.recorded_at.strftime('%Y-%m-%d') for a in analytics_history]
    user_data = [a.total_users for a in analytics_history]
    active_user_data = [a.active_users for a in analytics_history]
    
    context = {
        'total_users': total_users,
        'active_users': active_users,
        'text_summaries': text_summaries,
        'ai_humanizations': ai_humanizations,
        'media_summaries': media_summaries,
        'documents': documents,
        'helper_queries': helper_queries,
        'recent_activities': recent_activities,
        'feature_usage': feature_usage,
        'chart_data': {
            'dates': json.dumps(dates),
            'users': json.dumps(user_data),
            'active_users': json.dumps(active_user_data),
        }
    }
    
    return render(request, 'analytics/dashboard.html', context)

@login_required
@user_passes_test(admin_check)
def user_management(request):
    users = CustomUser.objects.all().order_by('-date_joined')
    return render(request, 'analytics/user_management.html', {
        'users': users
    })

@login_required
@user_passes_test(admin_check)
def toggle_user_status(request, user_id):
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        try:
            user = CustomUser.objects.get(id=user_id)
            user.is_active = not user.is_active
            user.save()
            
            return JsonResponse({
                'success': True,
                'is_active': user.is_active
            })
        except CustomUser.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'User not found'
            })
    
    return JsonResponse({
        'success': False,
        'error': 'Invalid request'
    })

@login_required
@user_passes_test(admin_check)
def feature_analytics(request):
    # Get usage by feature
    feature_usage = FeatureUsage.objects.values('feature').annotate(
        total_usage=models.Count('id'),
        total_duration=models.Sum('duration'),
        avg_duration=models.Avg('duration')
    ).order_by('-total_usage')
    
    # Get usage over time (last 7 days)
    seven_days_ago = timezone.now() - timedelta(days=7)
    daily_usage = FeatureUsage.objects.filter(
        start_time__gte=seven_days_ago
    ).extra({
        'date': "DATE(start_time)"
    }).values('date', 'feature').annotate(
        count=models.Count('id')
    ).order_by('date')
    
    # Prepare data for charts
    dates = sorted(set(usage['date'] for usage in daily_usage))
    features = set(usage['feature'] for usage in daily_usage)
    
    chart_data = {}
    for feature in features:
        chart_data[feature] = [0] * len(dates)
    
    for usage in daily_usage:
        date_idx = dates.index(usage['date'])
        chart_data[usage['feature']][date_idx] = usage['count']
    
    context = {
        'feature_usage': feature_usage,
        'chart_data': {
            'dates': json.dumps([str(date) for date in dates]),
            'features': json.dumps(list(features)),
            'usage_data': json.dumps(chart_data)
        }
    }
    
    return render(request, 'analytics/feature_analytics.html', context)

@login_required
@user_passes_test(admin_check)
def system_performance(request):
    # Get system performance metrics
    cpu_usage = psutil.cpu_percent(interval=1)
    memory_usage = psutil.virtual_memory().percent
    disk_usage = psutil.disk_usage('/').percent
    
    # Get database size
    db_path = settings.DATABASES['default']['NAME']
    db_size = os.path.getsize(db_path) if os.path.exists(db_path) else 0
    db_size_mb = round(db_size / (1024 * 1024), 2)
    
    # Get request statistics (last 24 hours)
    twenty_four_hours_ago = timezone.now() - timedelta(hours=24)
    
    # Get user activity in last 24 hours
    active_users_24h = UserActivity.objects.filter(
        login_time__gte=twenty_four_hours_ago
    ).values('user').distinct().count()
    
    # Get feature usage in last 24 hours
    feature_usage_24h = FeatureUsage.objects.filter(
        start_time__gte=twenty_four_hours_ago
    ).count()
    
    # Get average response times
    avg_response_times = FeatureUsage.objects.filter(
        start_time__gte=twenty_four_hours_ago
    ).aggregate(avg_duration=models.Avg('duration'))
    
    context = {
        'cpu_usage': cpu_usage,
        'memory_usage': memory_usage,
        'disk_usage': disk_usage,
        'db_size_mb': db_size_mb,
        'active_users_24h': active_users_24h,
        'feature_usage_24h': feature_usage_24h,
        'avg_response_time': avg_response_times['avg_duration'] or 0,
    }
    
    return render(request, 'analytics/system_performance.html', context)

@login_required
@user_passes_test(admin_check)
def api_usage_analytics(request):
    # Get API usage statistics
    thirty_days_ago = timezone.now() - timedelta(days=30)
    
    # Group by feature and count usage
    api_usage = FeatureUsage.objects.filter(
        start_time__gte=thirty_days_ago
    ).values('feature').annotate(
        total_usage=models.Count('id'),
        avg_duration=models.Avg('duration'),
        max_duration=models.Max('duration'),
        min_duration=models.Min('duration')
    ).order_by('-total_usage')
    
    # Get daily usage for charts
    daily_usage = FeatureUsage.objects.filter(
        start_time__gte=thirty_days_ago
    ).extra({
        'date': "DATE(start_time)"
    }).values('date').annotate(
        count=models.Count('id')
    ).order_by('date')
    
    # Prepare chart data
    dates = [str(usage['date']) for usage in daily_usage]
    usage_counts = [usage['count'] for usage in daily_usage]
    
    context = {
        'api_usage': api_usage,
        'chart_data': {
            'dates': json.dumps(dates),
            'usage_counts': json.dumps(usage_counts),
        }
    }
    
    return render(request, 'analytics/api_usage.html', context)

@login_required
@user_passes_test(admin_check)
def app_specific_analytics(request):
    # Get app-specific statistics
    thirty_days_ago = timezone.now() - timedelta(days=30)
    
    # Text Processing Analytics
    text_summaries = TextSummary.objects.filter(created_at__gte=thirty_days_ago).count()
    ai_humanizations = AIHumanization.objects.filter(created_at__gte=thirty_days_ago).count()
    
    # Media Processing Analytics
    media_summaries = MediaSummary.objects.filter(created_at__gte=thirty_days_ago).count()
    
    # Document Editor Analytics
    documents = Document.objects.filter(created_at__gte=thirty_days_ago).count()
    
    # Somo Helper Analytics
    helper_queries = HelperQuery.objects.filter(created_at__gte=thirty_days_ago).count()
    
    # Get daily usage per app
    text_daily = TextSummary.objects.filter(
        created_at__gte=thirty_days_ago
    ).extra({
        'date': "DATE(created_at)"
    }).values('date').annotate(count=models.Count('id')).order_by('date')
    
    media_daily = MediaSummary.objects.filter(
        created_at__gte=thirty_days_ago
    ).extra({
        'date': "DATE(created_at)"
    }).values('date').annotate(count=models.Count('id')).order_by('date')
    
    context = {
        'text_summaries': text_summaries,
        'ai_humanizations': ai_humanizations,
        'media_summaries': media_summaries,
        'documents': documents,
        'helper_queries': helper_queries,
        'text_daily': list(text_daily),
        'media_daily': list(media_daily),
    }
    
    return render(request, 'analytics/app_specific.html', context)