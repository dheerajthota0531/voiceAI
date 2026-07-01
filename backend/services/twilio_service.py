import json
import logging
from django.conf import settings
from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse, Gather
from django.urls import reverse

logger = logging.getLogger(__name__)

QUESTIONS = [
    "नमस्ते! मैं Ainterviews HR विभाग से बात कर रहा हूँ। कृपया अपना नाम बताएं।",
    "आपको कितने साल का कार्य अनुभव है?",
    "आपकी आखिरी नौकरी कब छोड़ी थी? कृपया तारीख बताएं।",
    "आपकी मौजूदा सैलरी या CTC कितनी है?",
    "आप कितनी सैलरी या CTC की उम्मीद कर रहे हैं?",
]

FINAL_MESSAGE = "बहुत-बहुत धन्यवाद! हम आपकी जानकारी की समीक्षा करेंगे और जल्द ही आपसे संपर्क करेंगे।"


class TwilioService:
    def __init__(self):
        self.account_sid = settings.TWILIO_ACCOUNT_SID
        self.auth_token = settings.TWILIO_AUTH_TOKEN
        self.from_number = settings.TWILIO_PHONE_NUMBER
        self.base_url = settings.TWILIO_WEBHOOK_BASE_URL
        self.client = None
        if self.account_sid and self.auth_token:
            self.client = Client(self.account_sid, self.auth_token)

    def is_configured(self):
        return bool(self.account_sid and self.auth_token and self.from_number and self.base_url)

    def make_call(self, to_number: str, interview_id: int) -> bool:
        if not self.client:
            logger.error("Twilio client not initialized")
            return False
        try:
            voice_url = f"{self.base_url}/api/interviews/twilio/voice/{interview_id}/"
            status_url = f"{self.base_url}/api/interviews/twilio/status/{interview_id}/"

            call = self.client.calls.create(
                to=to_number,
                from_=self.from_number,
                url=voice_url,
                status_callback=status_url,
                status_callback_event=["completed", "answered", "busy", "failed", "no-answer"],
                record=True,
                recording_status_callback=f"{self.base_url}/api/interviews/twilio/recording/{interview_id}/",
                recording_status_callback_event=["completed"],
            )
            logger.info(f"Call initiated to {to_number}: SID={call.sid}")
            return True
        except Exception as e:
            logger.error(f"Twilio call failed: {e}")
            return False

    def build_voice_twiml(self, interview_id: int) -> str:
        response = VoiceResponse()

        gather = Gather(
            input="speech",
            language="hi-IN",
            speech_timeout="auto",
            speech_model="phone_call",
            action=f"{self.base_url}/api/interviews/twilio/gather/{interview_id}/0/",
            method="POST",
        )
        gather.say(QUESTIONS[0], voice="Polly.Aditi", language="hi-IN")
        response.append(gather)

        response.say("माफ कीजिए, हम आपको सुन नहीं पाए। कृपया दोबारा प्रयास करें।",
                     voice="Polly.Aditi", language="hi-IN")
        response.redirect(
            f"{self.base_url}/api/interviews/twilio/voice/{interview_id}/",
            method="GET",
        )
        return str(response)

    def build_gather_twiml(self, interview_id: int, question_index: int) -> str:
        response = VoiceResponse()

        if question_index >= len(QUESTIONS):
            response.say(FINAL_MESSAGE, voice="Polly.Aditi", language="hi-IN")
            response.hangup()
            return str(response)

        gather = Gather(
            input="speech",
            language="hi-IN",
            speech_timeout="auto",
            speech_model="phone_call",
            action=f"{self.base_url}/api/interviews/twilio/gather/{interview_id}/{question_index}/",
            method="POST",
        )
        gather.say(QUESTIONS[question_index], voice="Polly.Aditi", language="hi-IN")
        response.append(gather)

        response.say("माफ कीजिए, हम आपको सुन नहीं पाए। कृपया दोबारा प्रयास करें।",
                     voice="Polly.Aditi", language="hi-IN")
        response.redirect(
            f"{self.base_url}/api/interviews/twilio/gather/{interview_id}/{question_index}/",
            method="GET",
        )
        return str(response)

    def end_call_twiml(self) -> str:
        response = VoiceResponse()
        response.say(FINAL_MESSAGE, voice="Polly.Aditi", language="hi-IN")
        response.hangup()
        return str(response)
