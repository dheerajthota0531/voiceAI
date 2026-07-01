from django.contrib import admin
from .models import Candidate


@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "work_experience_years", "current_ctc", "expected_ctc", "created_at")
    search_fields = ("name", "phone", "email")
