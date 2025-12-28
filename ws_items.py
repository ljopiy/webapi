import json
from datetime import datetime
from typing import List

from fastapi import WebSocket, WebSocketDisconnect

class ItemWebSocketManager:
    def __init__(self) -> None:
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.append(websocket)

    async def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def send_message_to_all(self, message: str) -> None:
        for connection in list(self.active_connections):
            try:
                await connection.send_text(message)
            except Exception:
                # если клиент отвалился — просто удаляем
                try:
                    await connection.close()
                except Exception:
                    pass
                if connection in self.active_connections:
                    self.active_connections.remove(connection)

    async def broadcast_item_event(self, event_type: str, data: dict) -> None:
        message = json.dumps(
            {
                "type": event_type,
                "timestamp": datetime.utcnow().isoformat(),
                "data": data,
            }
        )
        await self.send_message_to_all(message)


manager = ItemWebSocketManager()