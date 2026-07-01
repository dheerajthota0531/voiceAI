import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer

logger = logging.getLogger(__name__)


class InterviewConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.interview_id = self.scope["url_route"]["kwargs"]["interview_id"]
        self.room_group_name = f"interview_{self.interview_id}"

        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close()
            return

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()
        logger.info(f"WebSocket connected: interview {self.interview_id} by {user}")

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)
        logger.info(f"WebSocket disconnected: interview {self.interview_id}")

    async def receive(self, text_data):
        data = json.loads(text_data)
        msg_type = data.get("type")

        if msg_type == "audio_chunk":
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "audio_chunk",
                    "chunk": data["chunk"],
                    "sequence": data.get("sequence", 0),
                },
            )

    async def interview_update(self, event):
        await self.send(text_data=json.dumps({
            "type": "interview_update",
            "data": event["data"],
        }))

    async def ai_message(self, event):
        await self.send(text_data=json.dumps({
            "type": "ai_message",
            "role": "ai",
            "content": event["content"],
            "audio_url": event.get("audio_url", ""),
            "sequence": event.get("sequence", 0),
            "is_final": event.get("is_final", False),
        }))

    async def candidate_message(self, event):
        await self.send(text_data=json.dumps({
            "type": "candidate_message",
            "role": "candidate",
            "content": event["content"],
            "sequence": event.get("sequence", 0),
        }))

    async def interview_complete(self, event):
        await self.send(text_data=json.dumps({
            "type": "interview_complete",
            "score": event["score"],
            "score_breakdown": event["score_breakdown"],
            "extracted_data": event["extracted_data"],
        }))

    async def error(self, event):
        await self.send(text_data=json.dumps({
            "type": "error",
            "message": event["message"],
        }))

    async def audio_chunk(self, event):
        await self.send(text_data=json.dumps({
            "type": "audio_chunk",
            "chunk": event["chunk"],
            "sequence": event.get("sequence", 0),
        }))
