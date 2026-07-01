from rest_framework import serializers
from .models import Interview, InterviewMessage
from apps.candidates.serializers import CandidateSerializer


class InterviewMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = InterviewMessage
        fields = ("id", "role", "content", "audio_url", "timestamp")
        read_only_fields = ("id", "timestamp")


class InterviewListSerializer(serializers.ModelSerializer):
    candidate_details = CandidateSerializer(source="candidate", read_only=True)

    class Meta:
        model = Interview
        fields = (
            "id",
            "candidate",
            "candidate_name",
            "candidate_phone",
            "status",
            "score",
            "duration_seconds",
            "created_at",
            "completed_at",
            "candidate_details",
        )
        read_only_fields = ("id", "score", "duration_seconds", "created_at", "completed_at")


class InterviewDetailSerializer(serializers.ModelSerializer):
    messages = InterviewMessageSerializer(many=True, read_only=True)
    candidate_details = CandidateSerializer(source="candidate", read_only=True)

    class Meta:
        model = Interview
        fields = (
            "id",
            "hr_user",
            "candidate",
            "candidate_name",
            "candidate_phone",
            "status",
            "score",
            "score_breakdown",
            "extracted_data",
            "transcript",
            "messages",
            "duration_seconds",
            "created_at",
            "updated_at",
            "completed_at",
            "candidate_details",
        )
        read_only_fields = (
            "id", "hr_user", "status", "score", "score_breakdown",
            "extracted_data", "transcript", "duration_seconds",
            "created_at", "updated_at", "completed_at",
        )


class StartInterviewSerializer(serializers.Serializer):
    candidate_id = serializers.IntegerField(required=False, allow_null=True)
    candidate_name = serializers.CharField(required=False, allow_blank=True, default="")
    candidate_phone = serializers.CharField(required=True)
