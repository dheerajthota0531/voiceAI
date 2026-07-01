from rest_framework import serializers
from .models import Candidate


class CandidateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Candidate
        fields = (
            "id",
            "hr_user",
            "name",
            "phone",
            "email",
            "work_experience_years",
            "last_working_date",
            "current_ctc",
            "expected_ctc",
            "notes",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "hr_user", "created_at", "updated_at")

    def create(self, validated_data):
        validated_data["hr_user"] = self.context["request"].user
        return super().create(validated_data)


class CandidateSimpleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Candidate
        fields = ("id", "name", "phone", "created_at")
