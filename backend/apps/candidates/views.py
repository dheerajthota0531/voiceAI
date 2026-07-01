from rest_framework import viewsets
from .models import Candidate
from .serializers import CandidateSerializer


class CandidateViewSet(viewsets.ModelViewSet):
    serializer_class = CandidateSerializer

    def get_queryset(self):
        return Candidate.objects.filter(hr_user=self.request.user)
