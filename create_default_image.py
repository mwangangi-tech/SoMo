#!/usr/bin/env python3
import os
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
import sys
import django
import os

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'somo.settings')
django.setup()

from django.conf import settings

def create_default_profile_image():
    # Create images directory if it doesn't exist
    os.makedirs('static/images', exist_ok=True)
    
    # Create a simple default profile image
    size = (200, 200)
    background_color = (59, 130, 246)  # Blue color
    text_color = (255, 255, 255)  # White color
    
    # Create image
    image = Image.new('RGB', size, background_color)
    draw = ImageDraw.Draw(image)
    
    # Draw a simple user icon
    draw.ellipse((50, 50, 150, 150), outline=text_color, width=5)
    
    # Draw a person shape
    draw.ellipse((75, 75, 125, 125), fill=text_color)  # Head
    draw.rectangle((87, 125, 113, 175), fill=text_color)  # Body
    
    # Save image
    image_path = 'static/images/default_profile.png'
    image.save(image_path, 'PNG')
    print(f"Default profile image created at {image_path}")
    
    # Also create in media directory for immediate use
    os.makedirs('media/default_images', exist_ok=True)
    media_image_path = 'media/default_images/default_profile.png'
    image.save(media_image_path, 'PNG')
    print(f"Default profile image also created at {media_image_path}")

if __name__ == "__main__":
    create_default_profile_image()
