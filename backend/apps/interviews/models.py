from django.db import models
from django.contrib.auth.models import User
from apps.candidates.models import Candidate


class Interview(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    hr_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="interviews")
    candidate = models.ForeignKey(
        Candidate, on_delete=models.SET_NULL, null=True, blank=True, related_name="interviews"
    )
    candidate_phone = models.CharField(max_length=20, blank=True, default="")
    candidate_name = models.CharField(max_length=255, blank=True, default="")

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    score = models.FloatField(null=True, blank=True)
    score_breakdown = models.JSONField(default=dict, blank=True)
    extracted_data = models.JSONField(default=dict, blank=True)
    transcript = models.JSONField(default=list, blank=True)

    ai_audio_url = models.URLField(blank=True, default="")
    duration_seconds = models.IntegerField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"Interview #{self.pk} - {self.candidate_name or self.candidate_phone}"


class InterviewMessage(models.Model):
    class Role(models.TextChoices):
        AI = "ai", "AI"
        CANDIDATE = "candidate", "Candidate"

    interview = models.ForeignKey(Interview, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=10, choices=Role.choices)
    content = models.TextField()
    audio_url = models.URLField(blank=True, default="")
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("timestamp",)

    def __str__(self):
        return f"[{self.role}] {self.content[:50]}"
