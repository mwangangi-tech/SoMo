from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from accounts.models import CustomUser, UserActivity, FeatureUsage
from text_processing.models import TextSummary, AIHumanization
from media_processing.models import MediaSource, MediaSummary
from document_editor.models import Document
from somo_helper.models import HelperQuery
from chat.models import ChatRoom, ChatMessage
from analytics.models import SystemAnalytics

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'full_name', 'is_online', 'last_activity', 'is_active')
    list_filter = ('is_online', 'is_active', 'theme_preference')
    search_fields = ('username', 'email', 'full_name')
    readonly_fields = ('last_login', 'date_joined', 'last_activity')
    
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal Info', {'fields': ('full_name', 'email', 'profile_picture')}),
        ('Preferences', {'fields': ('theme_preference',)}),
        ('Status', {'fields': ('is_online', 'last_activity')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )

@admin.register(UserActivity)
class UserActivityAdmin(admin.ModelAdmin):
    list_display = ('user', 'login_time', 'logout_time', 'ip_address')
    list_filter = ('login_time',)
    search_fields = ('user__username', 'ip_address')

@admin.register(FeatureUsage)
class FeatureUsageAdmin(admin.ModelAdmin):
    list_display = ('user', 'feature', 'start_time', 'end_time', 'duration')
    list_filter = ('feature', 'start_time')
    search_fields = ('user__username', 'feature')

@admin.register(TextSummary)
class TextSummaryAdmin(admin.ModelAdmin):
    list_display = ('user', 'created_at', 'word_count', 'summary_ratio')
    list_filter = ('created_at',)
    search_fields = ('user__username', 'original_text', 'summarized_text')

@admin.register(AIHumanization)
class AIHumanizationAdmin(admin.ModelAdmin):
    list_display = ('user', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__username', 'ai_text', 'humanized_text')

@admin.register(MediaSource)
class MediaSourceAdmin(admin.ModelAdmin):
    list_display = ('user', 'source_type', 'created_at')
    list_filter = ('source_type', 'created_at')
    search_fields = ('user__username', 'url')

@admin.register(MediaSummary)
class MediaSummaryAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__username', 'title', 'summary')

@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'format', 'updated_at')
    list_filter = ('format', 'updated_at')
    search_fields = ('user__username', 'title', 'content')

@admin.register(HelperQuery)
class HelperQueryAdmin(admin.ModelAdmin):
    list_display = ('user', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__username', 'query', 'response')

@admin.register(ChatRoom)
class ChatRoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'host', 'created_at', 'is_active')
    list_filter = ('is_active', 'created_at')
    search_fields = ('name', 'host__username')

@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ('user', 'room', 'timestamp')
    list_filter = ('timestamp',)
    search_fields = ('user__username', 'room__name', 'message')

@admin.register(SystemAnalytics)
class SystemAnalyticsAdmin(admin.ModelAdmin):
    list_display = ('recorded_at', 'total_users', 'active_users', 'total_text_summaries')
    list_filter = ('recorded_at',)
    readonly_fields = ('recorded_at',)

# Customize admin site
admin.site.site_header = "SOMO Administration"
admin.site.site_title = "SOMO Admin Portal"
admin.site.index_title = "Welcome to SOMO Administration"

class SoftDeleteAdmin(admin.ModelAdmin):
    def get_queryset(self, request):
        # Show all objects including deleted ones to admin
        return self.model.all_objects.all()

@admin.register(TextSummary)
class TextSummaryAdmin(SoftDeleteAdmin):
    list_display = ('user', 'created_at', 'word_count', 'summary_ratio', 'is_deleted')
    list_filter = ('created_at', 'is_deleted')
    search_fields = ('user__username', 'original_text', 'summarized_text')

@admin.register(AIHumanization)
class AIHumanizationAdmin(SoftDeleteAdmin):
    list_display = ('user', 'created_at', 'is_deleted')
    list_filter = ('created_at', 'is_deleted')
    search_fields = ('user__username', 'ai_text', 'humanized_text')



class SoftDeleteManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)
    
    def all_objects(self):
        return super().get_queryset()

# Add this manager to all models with soft delete
for model in [TextSummary, AIHumanization, MediaSource, MediaSummary, Document]:
    model.all_objects = models.Manager()
    model.objects = SoftDeleteManager()

@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'format', 'created_at', 'updated_at', 'is_deleted', 'deleted_at')
    list_filter = ('format', 'created_at', 'updated_at', 'is_deleted')
    search_fields = ('title', 'user__username', 'content')
    readonly_fields = ('created_at', 'updated_at', 'deleted_at')
    
    def get_queryset(self, request):
        # Show all documents including deleted ones to admin
        return Document.all_objects.all()