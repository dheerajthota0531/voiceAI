import json
import logging
import os
import uuid
from datetime import datetime
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from celery import shared_task
from django.utils import timezone
from django.conf import settings

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def run_interview(self, interview_id):
    from django.db import connection
    connection.close()

    from .models import Interview
    from services.twilio_service import TwilioService

    try:
        interview = Interview.objects.get(id=interview_id)
    except Interview.DoesNotExist:
        logger.error(f"Interview {interview_id} not found")
        return

    twilio = TwilioService()
    channel_layer = get_channel_layer()
    room_group = f"interview_{interview_id}"

    def send_event(event_type, **kwargs):
        try:
            async_to_sync(channel_layer.group_send)(room_group, {
                "type": event_type,
                **kwargs,
            })
        except Exception as e:
            logger.warning(f"Failed to send WS event: {e}")

    if not twilio.is_configured():
        logger.warning("Twilio not configured. Running simulated interview.")
        _run_simulated_interview(interview_id)
        return

    phone = interview.candidate_phone
    if not phone:
        interview.status = Interview.Status.FAILED
        interview.save(update_fields=["status"])
        send_event("interview_update", data={"status": "failed", "error": "No phone number"})
        logger.error(f"No phone for interview {interview_id}")
        return

    success = twilio.make_call(phone, interview_id)

    if success:
        interview.status = Interview.Status.IN_PROGRESS
        interview.save(update_fields=["status"])
        send_event("interview_update", data={
            "status": "in_progress",
            "message": f"Calling {phone}...",
        })
        logger.info(f"Call initiated for interview {interview_id} to {phone}")
    else:
        interview.status = Interview.Status.FAILED
        interview.save(update_fields=["status"])
        send_event("interview_update", data={"status": "failed", "error": "Call initiation failed"})
        logger.error(f"Call failed for interview {interview_id}")


@shared_task(bind=True, max_retries=2, default_retry_delay=10)
def process_recording(self, interview_id, recording_url):
    from django.db import connection
    connection.close()

    from .models import Interview, InterviewMessage
    from services.voice_service import VoiceService

    try:
        interview = Interview.objects.get(id=interview_id)
    except Interview.DoesNotExist:
        logger.error(f"Interview {interview_id} not found for recording processing")
        return

    logger.info(f"Processing recording for interview {interview_id}: {recording_url}")

    voice = VoiceService()
    if voice.whisper_model is None:
        logger.warning("Whisper not available, skipping recording processing")
        return

    try:
        import httpx
        response = httpx.get(recording_url + ".mp3", follow_redirects=True, timeout=120)
        if response.status_code != 200:
            logger.error(f"Failed to download recording: {response.status_code}")
            return

        transcript = voice.speech_to_text(response.content, language="hi")
        logger.info(f"Recording transcript for interview {interview_id}: {transcript[:200]}")

        if transcript:
            interview.transcript = interview.transcript or []
            interview.transcript.append({
                "role": "recording_transcript",
                "content": transcript,
                "timestamp": str(timezone.now()),
            })
            interview.save(update_fields=["transcript"])
    except Exception as e:
        logger.error(f"Failed to process recording: {e}")


@shared_task(bind=True, max_retries=2, default_retry_delay=10)
def process_extraction(self, interview_id, question_index, speech_result):
    from django.db import connection
    connection.close()

    from .models import Interview, InterviewMessage
    from services.ai_service import AIService
    from services.twilio_service import QUESTIONS

    try:
        interview = Interview.objects.get(id=interview_id)
    except Interview.DoesNotExist:
        logger.error(f"Interview {interview_id} not found for extraction")
        return

    question = QUESTIONS[question_index] if question_index < len(QUESTIONS) else ""
    existing = interview.extracted_data or {}
    ai = AIService()
    extracted = ai.extract_information(question, speech_result, existing)
    if extracted:
        existing.update(extracted)
        interview.extracted_data = existing
        interview.save(update_fields=["extracted_data"])
        logger.info(f"Extracted data for interview {interview_id}: {extracted}")


@shared_task(bind=True, max_retries=2, default_retry_delay=10)
def finalize_interview_task(self, interview_id):
    from django.db import connection
    connection.close()

    from .models import Interview, InterviewMessage
    from services.ai_service import AIService
    from services.ranking_service import RankingService
    from services.twilio_service import QUESTIONS
    from channels.layers import get_channel_layer
    from asgiref.sync import async_to_sync
    from django.utils import timezone

    try:
        interview = Interview.objects.get(id=interview_id)
    except Interview.DoesNotExist:
        logger.error(f"Interview {interview_id} not found for finalization")
        return

    messages = InterviewMessage.objects.filter(interview=interview).order_by("timestamp")
    responses = []
    current_q = ""
    for msg in messages:
        if msg.role == "ai":
            current_q = msg.content
        elif msg.role == "candidate" and current_q:
            responses.append({"question": current_q, "answer": msg.content})

    extracted = interview.extracted_data or {}
    ranking = RankingService()
    ai = AIService()
    score_result = ranking.calculate_score(responses, extracted)
    score_result_llm = ai.score_interview(responses, extracted)

    interview.status = Interview.Status.COMPLETED
    interview.score = score_result_llm.get("overall_score", score_result["overall_score"])
    interview.score_breakdown = score_result_llm.get("breakdown", score_result["breakdown"])
    interview.completed_at = timezone.now()
    interview.save()

    if interview.candidate:
        c = interview.candidate
        if extracted.get("name") and not c.name:
            c.name = extracted["name"]
        if extracted.get("work_experience_years") is not None:
            c.work_experience_years = extracted["work_experience_years"]
        if extracted.get("current_ctc") is not None:
            c.current_ctc = extracted["current_ctc"]
        if extracted.get("expected_ctc") is not None:
            c.expected_ctc = extracted["expected_ctc"]
        c.save()

    channel_layer = get_channel_layer()
    try:
        async_to_sync(channel_layer.group_send)(
            f"interview_{interview_id}",
            {
                "type": "interview_complete",
                "score": interview.score,
                "score_breakdown": interview.score_breakdown,
                "extracted_data": extracted,
            },
        )
    except Exception as e:
        logger.warning(f"WS send failed: {e}")

    logger.info(f"Interview {interview_id} completed. Score: {interview.score}")


def _run_simulated_interview(interview_id):
    from .models import Interview, InterviewMessage
    from services.ai_service import AIService
    from services.ranking_service import RankingService

    try:
        interview = Interview.objects.get(id=interview_id)
    except Interview.DoesNotExist:
        logger.error(f"Interview {interview_id} not found")
        return

    ai = AIService()
    ranking = RankingService()
    channel_layer = get_channel_layer()
    room_group = f"interview_{interview_id}"

    def send_event(event_type, **kwargs):
        try:
            async_to_sync(channel_layer.group_send)(room_group, {
                "type": event_type,
                **kwargs,
            })
        except Exception as e:
            logger.warning(f"Failed to send WS event: {e}")

    send_event("interview_update", data={"status": "in_progress", "mode": "simulated"})

    interview.status = Interview.Status.IN_PROGRESS
    interview.save(update_fields=["status"])

    questions = [
        "नमस्ते! मैं HR विभाग से बात कर रहा हूँ। कृपया अपना नाम बताएं।",
        "आपको कितने साल का कार्य अनुभव है?",
        "आपकी आखिरी नौकरी कब छोड़ी थी? कृपया तारीख बताएं।",
        "आपकी मौजूदा सैलरी या CTC कितनी है?",
        "आप कितनी सैलरी या CTC की उम्मीद कर रहे हैं?",
        "बहुत-बहुत धन्यवाद! हम आपकी जानकारी की समीक्षा करेंगे और जल्द ही आपसे संपर्क करेंगे।",
    ]

    full_transcript = []
    extracted_info = {}
    responses = []

    for i, question in enumerate(questions):
        send_event("ai_message", content=question, audio_url="", sequence=i,
                   is_final=(i == len(questions) - 1))
        InterviewMessage.objects.create(
            interview=interview,
            role=InterviewMessage.Role.AI,
            content=question,
        )
        full_transcript.append({"role": "ai", "content": question})

        if i == len(questions) - 1:
            break

        candidate_response = ai.simulate_candidate_response(question, extracted_info)
        send_event("candidate_message", content=candidate_response, sequence=i)
        InterviewMessage.objects.create(
            interview=interview,
            role=InterviewMessage.Role.CANDIDATE,
            content=candidate_response,
        )
        full_transcript.append({"role": "candidate", "content": candidate_response})
        responses.append({"question": question, "answer": candidate_response})

        extracted = ai.extract_information(question, candidate_response, extracted_info)
        extracted_info.update(extracted)

    score_result = ranking.calculate_score(responses, extracted_info)
    score_llm = ai.score_interview(responses, extracted_info)

    interview.status = Interview.Status.COMPLETED
    interview.score = score_llm.get("overall_score", score_result["overall_score"])
    interview.score_breakdown = score_llm.get("breakdown", score_result["breakdown"])
    interview.extracted_data = extracted_info
    interview.transcript = full_transcript
    interview.completed_at = timezone.now()
    interview.save()

    if interview.candidate:
        c = interview.candidate
        if extracted_info.get("work_experience_years") is not None:
            c.work_experience_years = extracted_info["work_experience_years"]
        if extracted_info.get("current_ctc") is not None:
            c.current_ctc = extracted_info["current_ctc"]
        if extracted_info.get("expected_ctc") is not None:
            c.expected_ctc = extracted_info["expected_ctc"]
        if extracted_info.get("name") and not c.name:
            c.name = extracted_info["name"]
        c.save()

    send_event("interview_complete",
               score=interview.score,
               score_breakdown=interview.score_breakdown,
               extracted_data=extracted_info)

    logger.info(f"Interview {interview_id} completed (simulated). Score: {interview.score}")
