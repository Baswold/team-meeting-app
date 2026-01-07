"""Base agent class that all agents inherit from."""
from abc import ABC, abstractmethod
from typing import List, AsyncIterator, Optional
import re

from ..chat.models import (
    ChatContext,
    Message,
    FileAttachment,
    AgentStatus,
)


class BaseAgent(ABC):
    """Abstract base class for all AI agents.

    Each agent must implement:
    - should_respond(): Returns confidence score (0-100) for whether to respond
    - generate_response(): Streams the response content
    - process_files(): Extracts context from uploaded files
    """

    def __init__(
        self,
        agent_id: str,
        name: str,
        personality: str,
        capabilities: List[str],
        color: str = "#888888",
    ):
        self.id = agent_id
        self.name = name
        self.personality = personality
        self.capabilities = [c.lower() for c in capabilities]
        self.color = color
        self.status = AgentStatus.IDLE

    @abstractmethod
    async def should_respond(self, context: ChatContext) -> float:
        """Calculate confidence score (0-100) for responding to this context.

        Higher score = more likely to respond. Return 0 to skip this message.

        Factors to consider:
        - Does the message relate to my capabilities?
        - Have I spoken recently? (avoid monopolizing)
        - Is someone else better suited to respond?
        - Does the message directly address me?
        """
        pass

    @abstractmethod
    async def generate_response(
        self, context: ChatContext
    ) -> AsyncIterator[str]:
        """Generate a streaming response to the context.

        Yields chunks of the response as they are generated.
        Should update self.status to TYPING while generating.
        """
        pass

    async def process_files(self, files: List[FileAttachment]) -> str:
        """Extract context from uploaded files.

        Default implementation reads text previews. Override for
        more sophisticated file processing (PDFs, images, etc).
        """
        if not files:
            return ""

        parts = []
        for file in files:
            if file.content_preview:
                parts.append(f"\n--- File: {file.filename} ---\n{file.content_preview}\n")

        return "\n".join(parts)

    def _check_direct_mention(self, context: ChatContext) -> bool:
        """Check if the message directly mentions this agent by name."""
        message_lower = context.current_message.content.lower()
        # Check for name mentions (case-insensitive)
        return any(
            name.lower() in message_lower
            for name in [self.name.lower(), self.id.lower()]
        )

    def _check_capability_match(
        self, message: str, context: ChatContext
    ) -> float:
        """Score how well the message matches my capabilities (0-50 points)."""
        if not self.capabilities:
            return 10  # Base score for generalist agents

        message_lower = message.lower()
        max_score = 0

        for capability in self.capabilities:
            # Direct keyword match
            if capability.lower() in message_lower:
                max_score = max(max_score, 30)

            # Related words check (simple implementation)
            capability_words = capability.split()
            for word in capability_words:
                if word.lower() in message_lower and len(word) > 3:
                    max_score = max(max_score, 20)

        return min(max_score, 50)

    def _calculate_recency_penalty(self, context: ChatContext) -> float:
        """Calculate penalty for having spoken recently (-20 points if recent)."""
        if not context.last_agent_ids:
            return 0

        # Check if I'm in the last 2 speakers
        recent_positions = [
            i for i, aid in enumerate(context.last_agent_ids) if aid == self.id
        ]

        if not recent_positions:
            return 0  # Haven't spoken recently, no penalty

        # Most recent position
        most_recent = min(recent_positions)

        if most_recent == 0:
            return -25  # Just spoke, strong penalty
        elif most_recent == 1:
            return -15  # Spoke second-to-last, moderate penalty
        else:
            return -5  # Spoke a while ago, small penalty

    def _calculate_gap_bonus(self, context: ChatContext) -> float:
        """Calculate bonus for not having spoken in a while (+30 points max)."""
        if not context.last_agent_ids:
            return 30  # Haven't spoken at all yet

        # Find my most recent position
        positions = [
            i for i, aid in enumerate(context.last_agent_ids) if aid == self.id
        ]

        if not positions:
            return 30  # Not in recent speakers, full bonus

        most_recent = min(positions)
        return (30 - most_recent * 10) if most_recent < 3 else 0

    def _build_system_prompt(self, context: ChatContext) -> str:
        """Build the system prompt including personality and context."""
        base = f"""You are {self.name}, an AI team member.

{self.personality}

You are collaborating with other AI agents in a team meeting. Be concise but thoughtful.
You can build on other agents' ideas. You don't need to respond to every message.
Only speak when you have something valuable to add."""

        # Add recent context
        if context.recent_history:
            recent = "\n\nRecent conversation:\n"
            for msg in context.recent_history[-5:]:
                role = msg.agent_name if msg.role == "agent" else "User"
                recent += f"{role}: {msg.content[:100]}...\n"
            base += recent

        return base

    async def build_conversation_context(self, context: ChatContext) -> str:
        """Build the full conversation context to send to the model."""
        parts = []

        # Recent messages
        for msg in context.recent_history:
            if msg.role == "user":
                parts.append(f"User: {msg.content}")
            else:
                parts.append(f"{msg.agent_name}: {msg.content}")

        # Current message
        parts.append(f"User: {context.current_message.content}")

        # File context
        if context.file_contexts:
            parts.append("\n[Attached files context provided]")

        return "\n\n".join(parts)
