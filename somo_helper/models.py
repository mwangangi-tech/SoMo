from django.db import models
from accounts.models import CustomUser

class HelperQuery(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='helper_queries')
    query = models.TextField()
    response = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"Query by {self.user.username} - {self.created_at}"
    
    def soft_delete(self):
        """Soft delete the query by marking it as deleted"""
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save()
    
    def restore(self):
        """Restore a soft-deleted query"""
        self.is_deleted = False
        self.deleted_at = None
        self.save()
    
    class Meta:
        ordering = ['-created_at']