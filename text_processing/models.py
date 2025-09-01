from django.db import models
from accounts.models import CustomUser

class TextSummary(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='text_summaries')
    original_text = models.TextField()
    summarized_text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    word_count = models.IntegerField(default=0)
    summary_ratio = models.FloatField(default=0.0)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"Summary by {self.user.username} - {self.created_at}"
    
    def soft_delete(self):
        self.is_deleted = True
        from django.utils import timezone
        self.deleted_at = timezone.now()
        self.save()

class AIHumanization(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='ai_humanizations')
    ai_text = models.TextField()
    humanized_text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"Humanization by {self.user.username} - {self.created_at}"
    
    def soft_delete(self):
        self.is_deleted = True
        from django.utils import timezone
        self.deleted_at = timezone.now()
        self.save()