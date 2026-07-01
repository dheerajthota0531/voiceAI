from django.db import models
from django.contrib.auth.models import User


class Candidate(models.Model):
    hr_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="candidates")
    name = models.CharField(max_length=255, blank=True, default="")
    phone = models.CharField(max_length=20, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    work_experience_years = models.FloatField(null=True, blank=True)
    last_working_date = models.DateField(null=True, blank=True)
    current_ctc = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    expected_ctc = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    notes = models.TextField(blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return self.name or self.phone or f"Candidate #{self.pk}"
