from dataclasses import field
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel
from pydantic.dataclasses import dataclass


@dataclass
class WSInboundMessage:
    type: str
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class WSOutboundEvent:
    type: str
    room_id: str
    sender: str
    ts: str
    payload: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def build(
        cls, event_type: str, room_id: str, sender: str, payload: dict[str, Any]
    ) -> "WSOutboundEvent":
        return cls(
            type=event_type,
            room_id=room_id,
            sender=sender,
            ts=datetime.now(UTC).isoformat(),
            payload=payload,
        )


class MessageHistoryItem(BaseModel):
    id: str
    room_id: str
    sender: str
    text: str
    created_at: datetime
