from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Message


class MessageRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, room_id: str, sender: str, text: str) -> Message:
        message = Message(room_id=room_id, sender=sender, text=text)
        self.session.add(message)
        await self.session.commit()
        await self.session.refresh(message)
        return message

    async def list_room_messages(
        self, room_id: str, limit: int, before: datetime | None = None
    ) -> list[Message]:
        stmt = select(Message).where(Message.room_id == room_id)
        if before is not None:
            stmt = stmt.where(Message.created_at < before)
        stmt = stmt.order_by(Message.created_at.desc()).limit(limit)

        result = await self.session.execute(stmt)
        messages = list(result.scalars().all())
        messages.reverse()
        return messages