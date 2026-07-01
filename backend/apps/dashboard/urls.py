from django.urls import path
from . import views

urlpatterns = [
    path("stats/", views.DashboardStatsView.as_view(), name="dashboard-stats"),
    path("leaderboard/", views.LeaderboardView.as_view(), name="dashboard-leaderboard"),
]
