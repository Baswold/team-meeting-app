"""Data models for the chat system."""
from datetime import datetime
from enum import Enum
from typing import List, Optional, Any
from pydantic import BaseModel, Field
import uuid


class MessageRole(str, Enum):
    """Role of the message sender."""

    USER = "user"
    AGENT = "agent"
    SYSTEM = "system"


class AgentStatus(str, Enum):
    """Status of an agent."""

    IDLE = "idle"
    THINKING = "thinking"
    TYPING = "typing"
    OFFLINE = "offline"


class FileAttachment(BaseModel):
    """File attachment to a message."""

    filename: str
    content_type: str
    size: int
    content_preview: str = ""  # Text preview of file content
    file_path: Optional[str] = None  # Path to stored file


class Message(BaseModel):
    """A chat message."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    role: MessageRole
    agent_id: Optional[str] = None  # Set when role is AGENT
    agent_name: Optional[str] = None  # Friendly name for display
    content: str
    files: List[FileAttachment] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    is_complete: bool = True  # For streaming messages


class Agent(BaseModel):
    """Configuration and state for an AI agent."""

    id: str
    name: str
    provider: str  # "claude_cli", "anthropic", "openai", "gemini", "openrouter"
    model: str = ""
    personality: str = ""
    capabilities: List[str] = Field(default_factory=list)
    status: AgentStatus = AgentStatus.IDLE
    is_enabled: bool = True
    color: str = "#888888"  # Hex color for UI

    # API configuration (optional for CLI-based agents)
    api_key: Optional[str] = None

    class Config:
        use_enum_values = True


class Session(BaseModel):
    """A chat session with history."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = "New Conversation"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    messages: List[Message] = Field(default_factory=list)
    agents: List[Agent] = Field(default_factory=list)
    is_active: bool = True

    def add_message(self, message: Message) -> None:
        """Add a message to the session."""
        self.messages.append(message)
        self.updated_at = datetime.utcnow()

    def get_recent_messages(self, limit: int = 20) -> List[Message]:
        """Get recent messages, most recent last."""
        return self.messages[-limit:]


class ChatContext(BaseModel):
    """Context passed to agents for response generation."""

    session: Session
    current_message: Message
    recent_history: List[Message] = Field(default_factory=list)
    file_contexts: List[str] = Field(default_factory=list)

    # For orchestrator: track conversation state
    last_agent_ids: List[str] = Field(default_factory=list)  # Recent speakers
    response_count: int = 0  # Number of agent responses since user message

    @classmethod
    def from_session(cls, session: Session, user_message: Message) -> "ChatContext":
        """Create context from a session and user message."""
        return cls(
            session=session,
            current_message=user_message,
            recent_history=session.get_recent_messages(10),
            last_agent_ids=[
                m.agent_id for m in session.messages[-5:] if m.role == MessageRole.AGENT
            ],
        )


class WebSocketMessage(BaseModel):
    """Message sent over WebSocket."""

    type: str  # "message", "status", "error", "typing", "agent_status"
    data: Any
    session_id: Optional[str] = None


class AgentResponse(BaseModel):
    """Response from an agent."""

    agent_id: str
    agent_name: str
    content: str
    is_complete: bool = True
    error: Optional[str] = None


class TypingIndicator(BaseModel):
    """Typing indicator for agent status."""

    agent_id: str
    agent_name: str
    status: AgentStatus
