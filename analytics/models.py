from django.db import models
from accounts.models import CustomUser

class SystemAnalytics(models.Model):
    total_users = models.IntegerField(default=0)
    active_users = models.IntegerField(default=0)
    total_text_summaries = models.IntegerField(default=0)
    total_media_summaries = models.IntegerField(default=0)
    total_documents = models.IntegerField(default=0)
    total_helper_queries = models.IntegerField(default=0)

    recorded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "System Analytics"
        ordering = ['-recorded_at']
    
    def __str__(self):
        return f"System Analytics - {self.recorded_at}"