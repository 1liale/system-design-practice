from fastapi import WebSocket
from starlette.websockets import WebSocketState


class ConnectionManager:
    def __init__(self):
        self.rooms: dict[str, set[WebSocket]] = {}

    """
    Connect a client to a room.
    """
    async def connect(self, room_id: str, websocket: WebSocket):
        if room_id not in self.rooms:
            self.rooms[room_id] = set()
        await websocket.accept()
        self.rooms[room_id].add(websocket)

    """
    Disconnect a client from a room.
    """
    def disconnect(self, room_id: str, websocket: WebSocket):
        if not room_id in self.rooms:
            return
        if websocket not in self.rooms[room_id]:
            return
        self.rooms[room_id].remove(websocket)
        if not self.rooms[room_id]:
            del self.rooms[room_id]
        
    """
    Broadcast a message to all connected clients in a room.
    """
    async def broadcast(self, room_id: str, event_dict: dict):
        if room_id not in self.rooms:
            return

        for websocket in list(self.rooms[room_id]):
            if websocket.client_state != WebSocketState.CONNECTED:
                continue
            await websocket.send_json(event_dict)