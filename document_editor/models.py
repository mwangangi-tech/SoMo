from django.db import models
from accounts.models import CustomUser

class DocumentManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)
    
    def all_objects(self):
        return super().get_queryset()

class Document(models.Model):
    FORMAT_CHOICES = [
        ('pdf', 'PDF'),
        ('docx', 'Microsoft Word'),
        ('txt', 'Plain Text'),
        ('html', 'HTML'),
    ]
    
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='documents')
    title = models.CharField(max_length=255)
    content = models.TextField()
    format = models.CharField(max_length=10, choices=FORMAT_CHOICES, default='pdf')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    objects = DocumentManager()
    all_objects = models.Manager()  # Includes deleted documents
    
    def __str__(self):
        return f"{self.title} by {self.user.username}"
    
    def soft_delete(self):
        self.is_deleted = True
        from django.utils import timezone
        self.deleted_at = timezone.now()
        self.save()