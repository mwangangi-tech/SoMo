import google.generativeai as genai
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import HelperQuery
from accounts.models import FeatureUsage

# Configure Gemini API
genai.configure(api_key=settings.GEMINI_API_KEY)

@login_required
def somo_helper(request):
    # Track feature usage
    usage, created = FeatureUsage.objects.get_or_create(
        user=request.user,
        feature='somo_helper',
        defaults={'start_time': timezone.now()}
    )
    
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        query = request.POST.get('query', '').strip()
        
        if not query:
            return JsonResponse({
                'success': False,
                'error': 'Query cannot be empty'
            })
        
        try:
            # Use Gemini API for response
            model = genai.GenerativeModel('gemini-2.5-flash')
            
            prompt = f"""
            You are SOMO Helper, an AI assistant for the SOMO platform.
            The user is asking: {query}
            
            Please provide a helpful, concise response. If the query is about platform functionality,
            guide the user to the appropriate feature. For general knowledge questions, provide accurate information.
            """
            
            response = model.generate_content(prompt)
            response_text = response.text
            
            # Save query and response
            HelperQuery.objects.create(
                user=request.user,
                query=query,
                response=response_text
            )
            
            # Update feature usage end time
            usage.end_time = timezone.now()
            usage.duration = usage.end_time - usage.start_time
            usage.save()
            
            return JsonResponse({
                'success': True,
                'response': response_text
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'Error generating response: {str(e)}'
            })
    
    return render(request, 'somo_helper/helper.html')

@login_required
def helper_history(request):
    # Filter only non-deleted queries
    queries = HelperQuery.objects.filter(user=request.user, is_deleted=False).order_by('-created_at')[:20]
    return render(request, 'somo_helper/history.html', {
        'queries': queries
    })

@login_required
@require_POST
def delete_helper_query(request, query_id):
    try:
        query = get_object_or_404(HelperQuery, id=query_id, user=request.user)
        query.soft_delete()
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({
            'success': False, 
            'error': str(e)
        })