from datetime import datetime

from app.models import Message
from app.repositories.messages import MessageRepository


class MessageService:
    def __init__(self, repository: MessageRepository):
        self.repository = repository

    async def create_chat_message(self, room_id: str, sender: str, text: str) -> Message:
        normalized_text = text.strip()
        if not normalized_text:
            raise ValueError("Message text cannot be empty.")
        if len(normalized_text) > 4000:
            raise ValueError("Message text exceeds maximum length.")
        return await self.repository.create(
            room_id=room_id, sender=sender, text=normalized_text
        )

    async def get_room_history(
        self, room_id: str, limit: int, before: datetime | None = None
    ) -> list[Message]:
        return await self.repository.list_room_messages(
            room_id=room_id, limit=limit, before=before
        )
