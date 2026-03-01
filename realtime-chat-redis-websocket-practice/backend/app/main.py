import asyncio
from contextlib import suppress
import dataclasses
from datetime import datetime
import json
import logging

from fastapi import Depends, FastAPI, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError
from redis.asyncio import Redis

from app.connection_manager import ConnectionManager
from app.dependencies import get_message_service
from app.db import (
    AsyncSessionLocal,
    check_db_health,
    close_db_engine,
    engine,
    init_db_schema,
)
from app.models import Base
from app.settings import settings
from app.services.messages import MessageService
from app.ws_schemas import MessageHistoryItem, WSInboundMessage, WSOutboundEvent

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="Realtime Chat Lab API")
logger = logging.getLogger(__name__)
FIRST_KEYSTROKE_TTL_SECONDS = 10
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def room_channel(room_id: str) -> str:
    return f"chat:room:{room_id}"


def first_keystroke_key(room_id: str, user_id: str) -> str:
    return f"typing:first:{room_id}:{user_id}"

async def publish_room_event(redis_client: Redis, event: WSOutboundEvent) -> None:
    room_id = event.room_id
    if not room_id:
        return
    channel = room_channel(room_id)
    await redis_client.publish(channel, json.dumps(dataclasses.asdict(event)))


async def register_first_keystroke(
    redis_client: Redis, room_id: str, user_id: str
) -> bool:
    key = first_keystroke_key(room_id, user_id)
    first_seen = await redis_client.set(
        key, "1", ex=FIRST_KEYSTROKE_TTL_SECONDS, nx=True
    )
    return bool(first_seen)

async def redis_subscriber_loop(app: FastAPI) -> None:
    redis_client: Redis = app.state.redis_client
    connection_manager: ConnectionManager = app.state.connection_manager
    pubsub = redis_client.pubsub()
    await pubsub.psubscribe("chat:room:*")
    logger.info("Redis subscriber listening on pattern: chat:room:*")

    try:
        while True:
            message = await pubsub.get_message(
                ignore_subscribe_messages=True, timeout=1.0
            )
            if message is None:
                await asyncio.sleep(0.01)
                continue

            raw_data = message.get("data")
            if not raw_data:
                continue

            if isinstance(raw_data, bytes):
                raw_data = raw_data.decode("utf-8")

            try:
                event_dict = json.loads(raw_data)
            except json.JSONDecodeError:
                logger.warning("Skipping malformed pub/sub payload: %s", raw_data)
                continue

            room_id = event_dict.get("room_id")
            if not room_id:
                continue
            await connection_manager.broadcast(room_id, event_dict)
    except asyncio.CancelledError:
        logger.info("Redis subscriber task cancelled.")
        raise
    except Exception:
        logger.exception("Redis subscriber loop crashed unexpectedly.")
        raise
    finally:
        await pubsub.aclose()
        logger.info("Redis subscriber closed.")

@app.websocket("/ws/{room_id}/{user_id}")
async def ws_endpoint(
    websocket: WebSocket,
    room_id: str,
    user_id: str,
    message_service: MessageService = Depends(get_message_service),
):
    redis_client: Redis = websocket.app.state.redis_client
    connection_manager = websocket.app.state.connection_manager
    await connection_manager.connect(room_id, websocket)
    joined_event = WSOutboundEvent.build(
        event_type="system",
        room_id=room_id,
        sender="system",
        payload={"action": "joined", "user_id": user_id},
    )
    await publish_room_event(redis_client, joined_event)
    try:
        while True:
            data = await websocket.receive_json()
            try:
                inbound_message = WSInboundMessage(**data)
            except ValidationError:
                error_event = WSOutboundEvent.build(
                    event_type="error",
                    room_id=room_id,
                    sender="system",
                    payload={"message": "Invalid message schema"},
                )
                await websocket.send_json(error_event.__dict__)
                continue

            if not inbound_message.type:
                error_event = WSOutboundEvent.build(
                    event_type="error",
                    room_id=room_id,
                    sender="system",
                    payload={"message": "Missing required field: type"},
                )
                await websocket.send_json(
                    error_event.__dict__
                )
                continue

            if inbound_message.type == "message":
                incoming_text = str(inbound_message.payload.get("text", "")).strip()
                if not incoming_text:
                    error_event = WSOutboundEvent.build(
                        event_type="error",
                        room_id=room_id,
                        sender="system",
                        payload={"message": "Missing required field: payload.text"},
                    )
                    await websocket.send_json(error_event.__dict__)
                    continue

                try:
                    saved_message = await message_service.create_chat_message(
                        room_id=room_id, sender=user_id, text=incoming_text
                    )
                except ValueError as exc:
                    error_event = WSOutboundEvent.build(
                        event_type="error",
                        room_id=room_id,
                        sender="system",
                        payload={"message": str(exc)},
                    )
                    await websocket.send_json(error_event.__dict__)
                    continue

                outbound_event = WSOutboundEvent.build(
                    event_type="message",
                    room_id=room_id,
                    sender=user_id,
                    payload={
                        "id": saved_message.id,
                        "text": saved_message.text,
                        "created_at": saved_message.created_at.isoformat(),
                    },
                )
            elif inbound_message.type in {"typing.started", "typing.stopped"}:
                outbound_event = WSOutboundEvent.build(
                    event_type=inbound_message.type,
                    room_id=room_id,
                    sender=user_id,
                    payload={},
                )
            elif inbound_message.type == "keystroke.first":
                is_first = await register_first_keystroke(
                    redis_client=redis_client, room_id=room_id, user_id=user_id
                )
                if not is_first:
                    continue
                outbound_event = WSOutboundEvent.build(
                    event_type="keystroke.first",
                    room_id=room_id,
                    sender=user_id,
                    payload={
                        "first_seen": True,
                        "ttl_seconds": FIRST_KEYSTROKE_TTL_SECONDS,
                    },
                )
            else:
                outbound_event = WSOutboundEvent.build(
                    event_type=inbound_message.type,
                    room_id=room_id,
                    sender=user_id,
                    payload=inbound_message.payload,
                )
            await publish_room_event(redis_client, outbound_event)
    except WebSocketDisconnect:
        pass
    finally:
        connection_manager.disconnect(room_id, websocket)
        left_event = WSOutboundEvent.build(
            event_type="system",
            room_id=room_id,
            sender="system",
            payload={"action": "left", "user_id": user_id},
        )
        await publish_room_event(redis_client, left_event)

@app.on_event("startup")
async def on_startup() -> None:
    logger.info("API startup complete. REDIS_URL=%s", settings.REDIS_URL)
    db_ok = await check_db_health()
    if not db_ok:
        raise RuntimeError("Database health check failed during startup.")
    app.state.db_engine = engine
    app.state.db_session_factory = AsyncSessionLocal
    await init_db_schema(Base.metadata)
    logger.info("Database connected with async pool.")

    app.state.redis_client = Redis.from_url(settings.REDIS_URL)
    await app.state.redis_client.ping()
    app.state.connection_manager = ConnectionManager()
    app.state.redis_subscriber_task = asyncio.create_task(
        redis_subscriber_loop(app), name="redis-subscriber-loop"
    )
    logger.info("Redis connected and subscriber task started.")


@app.on_event("shutdown")
async def on_shutdown() -> None:
    subscriber_task = getattr(app.state, "redis_subscriber_task", None)
    if subscriber_task is not None:
        subscriber_task.cancel()
        with suppress(asyncio.CancelledError):
            await subscriber_task

    redis_client = getattr(app.state, "redis_client", None)
    if redis_client is not None:
        await redis_client.aclose()
    await close_db_engine()
    logger.info("Shutdown complete. Redis connection and DB pool closed.")

@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"} 


@app.get("/rooms/{room_id}/messages", response_model=list[MessageHistoryItem])
async def get_room_messages(
    room_id: str,
    limit: int = Query(default=50, ge=1, le=100),
    before: datetime | None = Query(default=None),
    message_service: MessageService = Depends(get_message_service),
) -> list[MessageHistoryItem]:
    messages = await message_service.get_room_history(
        room_id=room_id, limit=limit, before=before
    )
    return [
        MessageHistoryItem(
            id=message.id,
            room_id=message.room_id,
            sender=message.sender,
            text=message.text,
            created_at=message.created_at,
        )
        for message in messages
    ]


