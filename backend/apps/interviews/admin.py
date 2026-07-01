from django.contrib import admin
from .models import Interview, InterviewMessage


class InterviewMessageInline(admin.TabularInline):
    model = InterviewMessage
    extra = 0
    readonly_fields = ("role", "content", "timestamp")


@admin.register(Interview)
class InterviewAdmin(admin.ModelAdmin):
    list_display = ("id", "candidate_name", "candidate_phone", "status", "score", "created_at")
    list_filter = ("status",)
    search_fields = ("candidate_name", "candidate_phone")
    inlines = (InterviewMessageInline,)
