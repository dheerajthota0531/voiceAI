import logging
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

from .models import Interview, InterviewMessage
from services.twilio_service import TwilioService, QUESTIONS
from .tasks import process_extraction, finalize_interview_task

logger = logging.getLogger(__name__)

twilio_service = TwilioService()


def _send_ws_event(interview_id, event_type, **kwargs):
    try:
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            f"interview_{interview_id}",
            {"type": event_type, **kwargs},
        )
    except Exception as e:
        logger.warning(f"WS send failed: {e}")


@csrf_exempt
def voice_webhook(request, interview_id):
    """Twilio calls this when the call connects. Returns TwiML for first question."""
    interview = get_object_or_404(Interview, id=interview_id)

    interview.status = Interview.Status.IN_PROGRESS
    interview.save(update_fields=["status"])
    _send_ws_event(interview_id, "interview_update", data={"status": "in_progress"})

    twiml = twilio_service.build_voice_twiml(interview_id)
    return HttpResponse(twiml, content_type="text/xml")


@csrf_exempt
def gather_webhook(request, interview_id, question_index):
    """Twilio calls this after the candidate responds to a question."""
    interview = get_object_or_404(Interview, id=interview_id)
    question_index = int(question_index)

    speech_result = request.POST.get("SpeechResult", "").strip()
    confidence = request.POST.get("Confidence", "0")
    call_status = request.POST.get("CallStatus", "")

    logger.info(f"Gather for interview {interview_id} Q{question_index}: '{speech_result}'")

    if speech_result:
        question = QUESTIONS[question_index] if question_index < len(QUESTIONS) else ""

        InterviewMessage.objects.create(
            interview=interview,
            role=InterviewMessage.Role.AI,
            content=question,
        )
        InterviewMessage.objects.create(
            interview=interview,
            role=InterviewMessage.Role.CANDIDATE,
            content=speech_result,
        )

        _send_ws_event(interview_id, "ai_message",
                       content=question, audio_url="", sequence=question_index, is_final=False)
        _send_ws_event(interview_id, "candidate_message",
                       content=speech_result, sequence=question_index)

        process_extraction.delay(interview_id, question_index, speech_result)

    next_index = question_index + 1

    if next_index >= len(QUESTIONS) or call_status in ("completed", "failed"):
        twiml = twilio_service.end_call_twiml()
        finalize_interview_task.delay(interview_id)
    else:
        twiml = twilio_service.build_gather_twiml(interview_id, next_index)

    return HttpResponse(twiml, content_type="text/xml")


@csrf_exempt
def status_webhook(request, interview_id):
    """Twilio calls this when call status changes."""
    interview = get_object_or_404(Interview, id=interview_id)
    call_status = request.POST.get("CallStatus", "")
    call_sid = request.POST.get("CallSid", "")
    duration = request.POST.get("CallDuration", "")

    logger.info(f"Call {call_sid} status: {call_status} for interview {interview_id}")

    if call_status in ("completed", "failed", "busy", "no-answer"):
        if call_status in ("busy", "no-answer", "failed"):
            interview.status = Interview.Status.FAILED
            interview.save(update_fields=["status"])
            _send_ws_event(interview_id, "interview_update",
                           data={"status": "failed", "error": f"Call {call_status}"})

    if duration:
        try:
            interview.duration_seconds = int(duration)
            interview.save(update_fields=["duration_seconds"])
        except (ValueError, TypeError):
            pass

    return HttpResponse("")


@csrf_exempt
def recording_webhook(request, interview_id):
    """Twilio calls this when the recording is ready."""
    interview = get_object_or_404(Interview, id=interview_id)
    recording_url = request.POST.get("RecordingUrl", "")
    recording_sid = request.POST.get("RecordingSid", "")

    logger.info(f"Recording ready for interview {interview_id}: {recording_url}")

    if recording_url:
        interview.ai_audio_url = recording_url
        interview.save(update_fields=["ai_audio_url"])

        from .tasks import process_recording
        process_recording.delay(interview_id, recording_url)

    return HttpResponse("")



