from fastapi import WebSocket
from typing import List, Dict, Any
import time
import asyncio

class ConnectionManager:
    """Manages active WebSocket connections for multi-role real-time synchronization."""
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        try:
            await websocket.send_json({
                "type": "CONNECTION_ESTABLISHED",
                "message": "Connected to CareNexa Real-Time Health Gateway"
            })
        except Exception:
            pass

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, event_type: str, data: Dict[str, Any]):
        """Broadcasts a typed real-time event payload to all connected clients."""
        if not self.active_connections:
            return
            
        payload = {
            "type": event_type,
            "data": data,
            "timestamp": time.time()
        }
        dead_connections = []
        for connection in self.active_connections:
            try:
                await connection.send_json(payload)
            except Exception:
                dead_connections.append(connection)
        
        for dead in dead_connections:
            self.disconnect(dead)

    def broadcast_sync(self, event_type: str, data: Dict[str, Any]):
        """Synchronous wrapper for broadcasting events from sync endpoints."""
        if not self.active_connections:
            return
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.broadcast(event_type, data))
        except RuntimeError:
            pass

# Global singleton
ws_hub = ConnectionManager()
