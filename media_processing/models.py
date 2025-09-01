from django.db import models
from accounts.models import CustomUser

class MediaSource(models.Model):
    SOURCE_TYPES = [
        ('youtube', 'YouTube'),
        ('spotify', 'Spotify'),
        ('upload', 'File Upload'),
    ]
    
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='media_sources')
    source_type = models.CharField(max_length=10, choices=SOURCE_TYPES)
    url = models.URLField(blank=True, null=True)
    media_file = models.FileField(upload_to='user_media/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.source_type} - {self.user.username}"
    
    def soft_delete(self):
        self.is_deleted = True
        from django.utils import timezone
        self.deleted_at = timezone.now()
        self.save()

class MediaSummary(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='media_summaries')
    media_source = models.ForeignKey(MediaSource, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    summary = models.TextField()
    key_points = models.JSONField()
    duration = models.DurationField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"Summary of {self.title} by {self.user.username}"
    
    def soft_delete(self):
        self.is_deleted = True
        from django.utils import timezone
        self.deleted_at = timezone.now()
        self.save()