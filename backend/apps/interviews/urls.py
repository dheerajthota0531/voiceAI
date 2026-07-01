from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from . import twilio_views

router = DefaultRouter()
router.register("", views.InterviewViewSet, basename="interview")

urlpatterns = [
    path("", include(router.urls)),
    # Twilio webhooks (no auth — Twilio signs requests)
    path("twilio/voice/<int:interview_id>/", twilio_views.voice_webhook, name="twilio-voice"),
    path("twilio/gather/<int:interview_id>/<int:question_index>/", twilio_views.gather_webhook, name="twilio-gather"),
    path("twilio/status/<int:interview_id>/", twilio_views.status_webhook, name="twilio-status"),
    path("twilio/recording/<int:interview_id>/", twilio_views.recording_webhook, name="twilio-recording"),
]
