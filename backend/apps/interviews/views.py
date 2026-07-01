from rest_framework import viewsets, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from .models import Interview
from .serializers import (
    InterviewListSerializer,
    InterviewDetailSerializer,
    StartInterviewSerializer,
)
from apps.candidates.models import Candidate
from .tasks import run_interview


class InterviewViewSet(viewsets.ModelViewSet):
    def get_serializer_class(self):
        if self.action == "retrieve":
            return InterviewDetailSerializer
        return InterviewListSerializer

    def get_queryset(self):
        return Interview.objects.filter(hr_user=self.request.user)

    @action(detail=False, methods=["post"])
    def start(self, request):
        serializer = StartInterviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        candidate = None
        if serializer.validated_data.get("candidate_id"):
            candidate = get_object_or_404(
                Candidate, id=serializer.validated_data["candidate_id"], hr_user=request.user
            )

        interview = Interview.objects.create(
            hr_user=request.user,
            candidate=candidate,
            candidate_name=serializer.validated_data.get("candidate_name", "")
            or (candidate.name if candidate else ""),
            candidate_phone=serializer.validated_data["candidate_phone"],
            status=Interview.Status.PENDING,
        )

        run_interview.delay(interview.id)

        return Response(
            InterviewDetailSerializer(interview, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def retry(self, request, pk=None):
        interview = self.get_object()
        interview.status = Interview.Status.PENDING
        interview.score = None
        interview.score_breakdown = {}
        interview.extracted_data = {}
        interview.transcript = []
        interview.messages.all().delete()
        interview.save()

        run_interview.delay(interview.id)

        return Response(InterviewDetailSerializer(interview, context={"request": request}).data)
