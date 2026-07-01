from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Avg, Count, Q
from django.utils import timezone
from datetime import timedelta
from apps.interviews.models import Interview
from apps.candidates.models import Candidate


class DashboardStatsView(generics.GenericAPIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        user = request.user
        interviews = Interview.objects.filter(hr_user=user)
        candidates = Candidate.objects.filter(hr_user=user)

        total_interviews = interviews.count()
        completed_interviews = interviews.filter(status=Interview.Status.COMPLETED).count()
        in_progress_interviews = interviews.filter(status=Interview.Status.IN_PROGRESS).count()
        pending_interviews = interviews.filter(status=Interview.Status.PENDING).count()

        avg_score = interviews.filter(
            status=Interview.Status.COMPLETED, score__isnull=False
        ).aggregate(avg=Avg("score"))["avg"] or 0

        total_candidates = candidates.count()
        candidates_with_data = candidates.filter(
            ~Q(name="") | Q(work_experience_years__isnull=False)
        ).count()

        recent_interviews = interviews.filter(
            status=Interview.Status.COMPLETED
        ).order_by("-completed_at")[:5].values(
            "id", "candidate_name", "score", "completed_at"
        )

        score_distribution = {
            "excellent": interviews.filter(score__gte=80, status=Interview.Status.COMPLETED).count(),
            "good": interviews.filter(
                score__gte=60, score__lt=80, status=Interview.Status.COMPLETED
            ).count(),
            "average": interviews.filter(
                score__gte=40, score__lt=60, status=Interview.Status.COMPLETED
            ).count(),
            "poor": interviews.filter(
                score__lt=40, status=Interview.Status.COMPLETED
            ).count(),
        }

        now = timezone.now()
        last_7_days = now - timedelta(days=7)
        weekly_interviews = interviews.filter(created_at__gte=last_7_days).count()

        return Response({
            "total_interviews": total_interviews,
            "completed_interviews": completed_interviews,
            "in_progress_interviews": in_progress_interviews,
            "pending_interviews": pending_interviews,
            "average_score": round(avg_score, 1),
            "total_candidates": total_candidates,
            "candidates_with_data": candidates_with_data,
            "recent_interviews": list(recent_interviews),
            "score_distribution": score_distribution,
            "weekly_interviews": weekly_interviews,
        })


class LeaderboardView(generics.GenericAPIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        user = request.user
        interviews = Interview.objects.filter(
            hr_user=user, status=Interview.Status.COMPLETED, score__isnull=False
        ).order_by("-score")

        results = []
        for idx, interview in enumerate(interviews, start=1):
            if interview.score >= 80:
                tier = "excellent"
            elif interview.score >= 60:
                tier = "good"
            elif interview.score >= 40:
                tier = "average"
            else:
                tier = "poor"

            results.append({
                "rank": idx,
                "interview_id": interview.id,
                "candidate_name": interview.candidate_name,
                "candidate_phone": interview.candidate_phone,
                "score": interview.score,
                "tier": tier,
                "completed_at": interview.completed_at,
            })

        return Response({
            "count": len(results),
            "results": results,
        })
