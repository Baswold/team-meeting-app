"""Main FastAPI application for the Team Meeting App."""
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Optional

from .config import config
from .chat.manager import ChatManager
from .chat.websocket import websocket_endpoint
from .chat.models import Session, Message, FileAttachment


# Global chat manager
chat_manager = ChatManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Initialize config
    config.init()

    # Load existing sessions
    chat_manager._load_sessions()

    print(f"Server started with {len(chat_manager.agents)} enabled agents:")
    for agent in chat_manager.agents:
        print(f"  - {agent.name} ({agent.id})")

    yield

    print("Server shutting down...")


# Create FastAPI app
app = FastAPI(
    title="Team Meeting App",
    description="Multi-agent chat interface for collaborative AI discussions",
    version="1.0.0",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic models for API
class CreateSessionRequest(BaseModel):
    name: Optional[str] = "New Conversation"


class SendMessageRequest(BaseModel):
    session_id: str
    content: str
    files: List[dict] = []


# API Routes

@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "name": "Team Meeting App",
        "version": "1.0.0",
        "agents_count": len(chat_manager.agents),
    }


@app.get("/api/agents")
async def get_agents():
    """Get list of all available agents."""
    return chat_manager.get_agent_info()


@app.get("/api/sessions")
async def list_sessions():
    """List all sessions."""
    sessions = chat_manager.list_sessions()
    return [s.model_dump(mode="json") for s in sessions]


@app.post("/api/sessions")
async def create_session(request: CreateSessionRequest = None):
    """Create a new session."""
    name = request.name if request else "New Conversation"
    session = chat_manager.create_session(name)
    return session.model_dump(mode="json")


@app.get("/api/sessions/{session_id}")
async def get_session(session_id: str):
    """Get a specific session."""
    session = chat_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session.model_dump(mode="json")


@app.delete("/api/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete a session."""
    success = chat_manager.delete_session(session_id)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"deleted": True}


@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload a file and extract its text content."""
    content = await file.read()

    file_attachment = await chat_manager.process_file_upload(
        filename=file.filename,
        content=content,
        content_type=file.content_type or "application/octet-stream",
    )

    return file_attachment.model_dump(mode="json")


@app.websocket("/ws/{session_id}")
async def websocket_route(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time chat."""
    await websocket_endpoint(websocket, session_id, chat_manager)


# Error handlers
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    return JSONResponse(
        status_code=500,
        content={"error": str(exc)},
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=config.PORT,
        reload=True,
    )
