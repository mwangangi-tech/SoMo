from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.contrib import messages
from .models import Document
from accounts.models import FeatureUsage
import io
from reportlab.pdfgen import canvas
from docx import Document as DocxDocument
from docx.shared import Pt
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT

@login_required
def document_editor(request, doc_id=None):
    # Track feature usage
    usage, created = FeatureUsage.objects.get_or_create(
        user=request.user,
        feature='document_editor',
        start_time=timezone.now(),
        defaults={'start_time': timezone.now()}
    )
    
    if doc_id:
        document = get_object_or_404(Document, id=doc_id, user=request.user, is_deleted=False)
    else:
        document = None
    
    if request.method == 'POST':
        title = request.POST.get('title', 'Untitled Document')
        content = request.POST.get('content', '')
        doc_format = request.POST.get('format', 'pdf')
        
        if document:
            document.title = title
            document.content = content
            document.format = doc_format
            document.save()
        else:
            document = Document.objects.create(
                user=request.user,
                title=title,
                content=content,
                format=doc_format
            )
        
        # Handle export if requested
        if 'export' in request.POST:
            return export_document(document)
        
        # Update feature usage end time
        usage.end_time = timezone.now()
        usage.duration = usage.end_time - usage.start_time
        usage.save()
        
        messages.success(request, 'Document saved successfully!')
        return render(request, 'document_editor/editor.html', {
            'document': document,
            'saved': True
        })
    
    return render(request, 'document_editor/editor.html', {
        'document': document
    })

@login_required
def document_list(request):
    documents = Document.objects.filter(user=request.user, is_deleted=False).order_by('-updated_at')
    return render(request, 'document_editor/list.html', {
        'documents': documents
    })

@login_required
def delete_document(request, doc_id):
    if request.method == 'POST':
        document = get_object_or_404(Document, id=doc_id, user=request.user)
        document.soft_delete()
        messages.success(request, 'Document deleted successfully!')
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False, 'error': 'Invalid request'})

def export_document(document):
    if document.format == 'pdf':
        return export_pdf(document)
    elif document.format == 'docx':
        return export_docx(document)
    elif document.format == 'txt':
        return export_txt(document)
    elif document.format == 'html':
        return export_html(document)

def export_pdf(document):
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer)
    
    # Set up PDF content
    p.setFont("Helvetica", 12)
    p.drawString(100, 800, document.title)
    
    y = 780
    for line in document.content.split('\n'):
        if y < 50:  # Add new page if needed
            p.showPage()
            p.setFont("Helvetica", 12)
            y = 800
        
        p.drawString(100, y, line)
        y -= 20
    
    p.showPage()
    p.save()
    
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{document.title}.pdf"'
    return response

def export_docx(document):
    doc = DocxDocument()
    
    # Add title
    title = doc.add_heading(document.title, 0)
    title.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    
    # Add content
    for paragraph in document.content.split('\n'):
        p = doc.add_paragraph(paragraph)
        p.paragraph_format.space_after = Pt(12)
    
    # Save to buffer
    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    
    response = HttpResponse(buffer, content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
    response['Content-Disposition'] = f'attachment; filename="{document.title}.docx"'
    return response

def export_txt(document):
    response = HttpResponse(document.content, content_type='text/plain')
    response['Content-Disposition'] = f'attachment; filename="{document.title}.txt"'
    return response

def export_html(document):
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>{document.title}</title>
        <meta charset="UTF-8">
    </head>
    <body>
        <h1>{document.title}</h1>
        <pre>{document.content}</pre>
    </body>
    </html>
    """
    
    response = HttpResponse(html_content, content_type='text/html')
    response['Content-Disposition'] = f'attachment; filename="{document.title}.html"'
    return response