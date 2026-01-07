"""Chat manager - handles sessions, messages, and agent orchestration."""
import asyncio
import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Callable
from pathlib import Path

from .models import (
    Session,
    Message,
    MessageRole,
    Agent,
    AgentStatus,
    FileAttachment,
    ChatContext,
)
from ..agents.orchestrator import AgentOrchestrator, orchestrate_conversation
from ..agents.claude_cli import ClaudeCLIAgent
from ..agents.gemini import GeminiAgent
from ..agents.anthropic import AnthropicAgent
from ..agents.openai import OpenAIAgent
from ..agents.openrouter import OpenRouterAgent
from ..config import config


class ChatManager:
    """Manages chat sessions and orchestrates agent responses."""

    def __init__(self):
        self.sessions: Dict[str, Session] = {}
        self._agents: List = []
        self._orchestrator: Optional[AgentOrchestrator] = None
        self._init_agents()

    def _init_agents(self) -> None:
        """Initialize all available agents."""
        self._agents = [
            ClaudeCLIAgent(),
            GeminiAgent(),
            AnthropicAgent(),
            OpenAIAgent(),
            OpenRouterAgent(),
        ]

        # Filter to enabled agents only
        self._agents = [a for a in self._agents if a.is_enabled]

        if self._agents:
            self._orchestrator = AgentOrchestrator(self._agents)

    @property
    def agents(self) -> List:
        """Get all enabled agents."""
        return self._agents

    @property
    def orchestrator(self) -> Optional[AgentOrchestrator]:
        """Get the agent orchestrator."""
        return self._orchestrator

    def create_session(self, name: str = "New Conversation") -> Session:
        """Create a new chat session."""
        session = Session(name=name)
        self.sessions[session.id] = self._save_session(session)
        return session

    def get_session(self, session_id: str) -> Optional[Session]:
        """Get a session by ID."""
        return self.sessions.get(session_id)

    def list_sessions(self) -> List[Session]:
        """List all sessions."""
        return list(self.sessions.values())

    def delete_session(self, session_id: str) -> bool:
        """Delete a session."""
        if session_id in self.sessions:
            del self.sessions[session_id]
            # Delete from disk
            session_path = os.path.join(config.SESSION_STORAGE_DIR, f"{session_id}.json")
            if os.path.exists(session_path):
                os.remove(session_path)
            return True
        return False

    def add_message(self, session_id: str, message: Message) -> Optional[Session]:
        """Add a message to a session."""
        session = self.get_session(session_id)
        if session:
            session.add_message(message)
            self._save_session(session)
            return session
        return None

    def _save_session(self, session: Session) -> Session:
        """Save a session to disk."""
        os.makedirs(config.SESSION_STORAGE_DIR, exist_ok=True)
        session_path = os.path.join(config.SESSION_STORAGE_DIR, f"{session.id}.json")

        with open(session_path, "w") as f:
            json.dump(session.model_dump(mode="json"), f, indent=2, default=str)

        return session

    def _load_sessions(self) -> None:
        """Load existing sessions from disk."""
        if not os.path.exists(config.SESSION_STORAGE_DIR):
            return

        for filename in os.listdir(config.SESSION_STORAGE_DIR):
            if filename.endswith(".json"):
                session_path = os.path.join(config.SESSION_STORAGE_DIR, filename)
                try:
                    with open(session_path, "r") as f:
                        data = json.load(f)
                        session = Session(**data)
                        self.sessions[session.id] = session
                except Exception as e:
                    print(f"Error loading session {filename}: {e}")

    async def process_user_message(
        self,
        session_id: str,
        content: str,
        files: List[FileAttachment] = None,
        on_message: Callable = None,
        on_status: Callable = None,
    ) -> List[Message]:
        """Process a user message and get agent responses.

        Args:
            session_id: The session ID
            content: The user's message content
            files: Optional file attachments
            on_message: Callback for streaming agent responses
            on_status: Callback for agent status updates

        Returns:
            List of agent messages sent in response
        """
        session = self.get_session(session_id)
        if not session:
            session = self.create_session()

        # Create user message
        user_message = Message(
            role=MessageRole.USER,
            content=content,
            files=files or [],
        )
        session.add_message(user_message)

        # Create context for agents
        context = ChatContext.from_session(session, user_message)

        # Process file contexts
        if files:
            for file in files:
                if file.content_preview:
                    context.file_contexts.append(file.content_preview)

        # Orchestrate conversation
        if self._orchestrator:
            agent_messages = await orchestrate_conversation(
                self._orchestrator,
                context,
                on_message=on_message or (lambda x: None),
                on_status=on_status or (lambda x, y: None),
            )

            # Add agent messages to session
            for msg in agent_messages:
                session.add_message(msg)

            self._save_session(session)
            return agent_messages

        return []

    async def process_file_upload(
        self, filename: str, content: bytes, content_type: str
    ) -> FileAttachment:
        """Process an uploaded file and extract text context.

        Args:
            filename: Original filename
            content: File content as bytes
            content_type: MIME type

        Returns:
            FileAttachment with preview content
        """
        # Save file
        os.makedirs(config.UPLOAD_DIR, exist_ok=True)
        safe_filename = f"{datetime.utcnow().timestamp()}_{filename}"
        file_path = os.path.join(config.UPLOAD_DIR, safe_filename)

        with open(file_path, "wb") as f:
            f.write(content)

        # Extract preview based on content type
        preview = await self._extract_file_preview(
            file_path, filename, content_type
        )

        return FileAttachment(
            filename=filename,
            content_type=content_type,
            size=len(content),
            content_preview=preview,
            file_path=file_path,
        )

    async def _extract_file_preview(
        self, file_path: str, filename: str, content_type: str
    ) -> str:
        """Extract text preview from a file."""
        try:
            # Text files
            if content_type.startswith("text/") or filename.endswith((".py", ".js", ".ts", ".tsx", ".jsx", ".json", ".md", ".txt", ".yaml", ".yml", ".toml", ".ini", ".cfg")):
                async with asyncio.to_thread(open, file_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = await f.read()
                    # Limit preview size
                    if len(content) > 10000:
                        content = content[:10000] + "\n... [truncated]"
                    return content

            # PDF files
            elif content_type == "application/pdf":
                try:
                    import pypdf
                    async with asyncio.to_thread(open, file_path, "rb") as f:
                        pdf_reader = pypdf.PdfReader(f)
                        text = ""
                        for page in pdf_reader.pages[:5]:  # First 5 pages
                            text += page.extract_text() + "\n"
                        if len(text) > 10000:
                            text = text[:10000] + "\n... [truncated]"
                        return text
                except ImportError:
                    return "[PDF preview not available - pypdf not installed]"

            # Image files (basic placeholder - could add vision)
            elif content_type.startswith("image/"):
                return f"[Image file: {filename}]"

            # Code files (extension-based)
            elif any(filename.endswith(ext) for ext in [".rs", ".go", ".java", ".cpp", ".c", ".h", ".cs"]):
                async with asyncio.to_thread(open, file_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = await f.read()
                    if len(content) > 10000:
                        content = content[:10000] + "\n... [truncated]"
                    return content

            else:
                return f"[Binary file: {filename}, {len(content)} bytes]"

        except Exception as e:
            return f"[Error reading file: {str(e)}]"

    def get_agent_info(self) -> List[dict]:
        """Get info about all agents for the frontend."""
        return [
            {
                "id": agent.id,
                "name": agent.name,
                "personality": agent.personality,
                "capabilities": agent.capabilities,
                "color": agent.color,
                "status": agent.status.value,
                "is_enabled": agent.is_enabled,
            }
            for agent in self._agents
        ]
