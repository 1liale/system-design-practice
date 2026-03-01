from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db_session
from app.repositories.messages import MessageRepository
from app.services.messages import MessageService


def get_message_repository(
    session: AsyncSession = Depends(get_db_session),
) -> MessageRepository:
    return MessageRepository(session=session)


def get_message_service(
    repository: MessageRepository = Depends(get_message_repository),
) -> MessageService:
    return MessageService(repository=repository)
