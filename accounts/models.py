from django.contrib.auth.models import AbstractUser
from django.db import models
import os

from django.db import models
from django.contrib.auth.models import AbstractUser
import os
from django.core.files.base import ContentFile
from io import BytesIO
from PIL import Image, ImageDraw
import urllib.request


def profile_picture_path(instance, filename):
    # File will be uploaded to MEDIA_ROOT/profile_pictures/user_<id>/<filename>
    ext = filename.split('.')[-1]
    filename = f"{instance.username}_profile.{ext}"
    return os.path.join('profile_pictures', filename)

class CustomUser(AbstractUser):
    email = models.EmailField(unique=True)
    profile_picture = models.ImageField(upload_to=profile_picture_path, default='default_profile.png')
    full_name = models.CharField(max_length=255)
    theme_preference = models.CharField(max_length=10, choices=[('light', 'Light'), ('dark', 'Dark')], default='light')
    is_online = models.BooleanField(default=False)
    last_activity = models.DateTimeField(auto_now=True)
    
    def save(self, *args, **kwargs):
        # Check if this is a new user or profile picture is being set to default
        if not self.profile_picture or self.profile_picture.name == 'default_profile.png':
            # Create a default avatar
            self.create_default_avatar()
        super().save(*args, **kwargs)
    
    def create_default_avatar(self):
        # Create a simple default avatar with user initials
        size = (200, 200)
        background_color = (59, 130, 246)  # Blue color
        text_color = (255, 255, 255)  # White color
        
        # Create image
        image = Image.new('RGB', size, background_color)
        draw = ImageDraw.Draw(image)
        
        # Get initials
        initials = ''.join([name[0].upper() for name in self.full_name.split()[:2]]) if self.full_name else self.username[0].upper()
        
        # Draw text
        # You might need to adjust font size and position based on your needs
        # For simplicity, we're using a basic approach
        from PIL import ImageFont
        try:
            font = ImageFont.truetype("arial.ttf", 80)
        except:
            font = ImageFont.load_default()
        
        # Calculate text position
        text_bbox = draw.textbbox((0, 0), initials, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]
        position = ((size[0] - text_width) // 2, (size[1] - text_height) // 2)
        
        draw.text(position, initials, fill=text_color, font=font)
        
        # Save to memory
        image_io = BytesIO()
        image.save(image_io, format='PNG')
        self.profile_picture.save(f'default_avatar_{self.username}.png', ContentFile(image_io.getvalue()), save=False)
    
    def get_profile_picture_url(self):
        if self.profile_picture and hasattr(self.profile_picture, 'url'):
            try:
                # Check if file exists
                if self.profile_picture.storage.exists(self.profile_picture.name):
                    return self.profile_picture.url
            except:
                pass
        return '/static/images/default_profile.png'
    
    def __str__(self):
        return self.username


class UserActivity(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    session_key = models.CharField(max_length=40)
    login_time = models.DateTimeField(auto_now_add=True)
    logout_time = models.DateTimeField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.login_time}"

class FeatureUsage(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    feature = models.CharField(max_length=100)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField(null=True, blank=True)
    duration = models.DurationField(null=True, blank=True)
    
    class Meta:
        verbose_name_plural = "Feature Usage"
    
    def __str__(self):
        return f"{self.user.username} - {self.feature}"