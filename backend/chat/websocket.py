"""WebSocket handler for real-time chat communication."""
import json
from typing import Dict, Set
from fastapi import WebSocket
from fastapi.websockets import WebSocketDisconnect

from .models import WebSocketMessage, AgentResponse, AgentStatus
from .manager import ChatManager


class ConnectionManager:
    """Manages WebSocket connections and broadcasts."""

    def __init__(self):
        # session_id -> set of WebSocket connections
        self.session_connections: Dict[str, Set[WebSocket]] = {}
        # connection -> session_id mapping
        self.connection_sessions: Dict[WebSocket, str] = {}

    async def connect(self, websocket: WebSocket, session_id: str) -> None:
        """Connect a websocket to a session."""
        await websocket.accept()

        if session_id not in self.session_connections:
            self.session_connections[session_id] = set()

        self.session_connections[session_id].add(websocket)
        self.connection_sessions[websocket] = session_id

        # Send initial agent status
        await self._send_agent_status(websocket, session_id)

    def disconnect(self, websocket: WebSocket) -> None:
        """Disconnect a websocket."""
        session_id = self.connection_sessions.get(websocket)
        if session_id and session_id in self.session_connections:
            self.session_connections[session_id].discard(websocket)
            if not self.session_connections[session_id]:
                del self.session_connections[session_id]
        self.connection_sessions.pop(websocket, None)

    async def send_to_session(
        self, session_id: str, message: WebSocketMessage
    ) -> None:
        """Send a message to all connections in a session."""
        if session_id not in self.session_connections:
            return

        for connection in self.session_connections[session_id]:
            try:
                await connection.send_json(message.model_dump(mode="json"))
            except Exception:
                # Connection might be dead
                self.disconnect(connection)

    async def broadcast_agent_response(
        self, session_id: str, response: AgentResponse
    ) -> None:
        """Broadcast an agent's streaming response."""
        message = WebSocketMessage(
            type="agent_message",
            data={
                "agent_id": response.agent_id,
                "agent_name": response.agent_name,
                "content": response.content,
                "is_complete": response.is_complete,
                "error": response.error,
            },
            session_id=session_id,
        )
        await self.send_to_session(session_id, message)

    async def broadcast_agent_status(
        self, session_id: str, agent_id: str, status: AgentStatus
    ) -> None:
        """Broadcast an agent's status change."""
        message = WebSocketMessage(
            type="agent_status",
            data={
                "agent_id": agent_id,
                "status": status.value,
            },
            session_id=session_id,
        )
        await self.send_to_session(session_id, message)

    async def _send_agent_status(
        self, websocket: WebSocket, session_id: str
    ) -> None:
        """Send current agent status to a new connection."""
        # This would be populated by the chat manager
        pass

    async def send_error(self, websocket: WebSocket, error: str) -> None:
        """Send an error message to a specific connection."""
        message = WebSocketMessage(
            type="error",
            data={"error": error},
        )
        try:
            await websocket.send_json(message.model_dump(mode="json"))
        except Exception:
            pass


# Global connection manager
manager = ConnectionManager()


async def handle_websocket_message(
    websocket: WebSocket,
    message: dict,
    chat_manager: ChatManager,
    session_id: str,
) -> None:
    """Handle an incoming WebSocket message from the client."""

    message_type = message.get("type")

    if message_type == "user_message":
        # User sent a chat message
        content = message.get("content", "")
        files = message.get("files", [])

        # Add user message
        from .models import Message, MessageRole, FileAttachment

        file_attachments = [
            FileAttachment(**f) for f in files
        ] if files else []

        # Create callbacks for streaming
        async def on_message(response: AgentResponse) -> None:
            await manager.broadcast_agent_response(session_id, response)

        async def on_status(agent_id: str, status: AgentStatus) -> None:
            await manager.broadcast_agent_status(session_id, agent_id, status)

        # Process the message (this will trigger agent responses)
        await chat_manager.process_user_message(
            session_id=session_id,
            content=content,
            files=file_attachments,
            on_message=on_message,
            on_status=on_status,
        )

    elif message_type == "typing":
        # User is typing (could show this to other connected clients)
        pass

    elif message_type == "ping":
        # Keepalive
        await websocket.send_json({"type": "pong"})


async def websocket_endpoint(
    websocket: WebSocket,
    session_id: str,
    chat_manager: ChatManager,
) -> None:
    """WebSocket endpoint handler."""
    await manager.connect(websocket, session_id)

    try:
        while True:
            data = await websocket.receive_json()
            await handle_websocket_message(websocket, data, chat_manager, session_id)

    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        await manager.send_error(websocket, str(e))
        manager.disconnect(websocket)
