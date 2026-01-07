"""Anthropic API agent."""
import asyncio
from typing import AsyncIterator

from .base import BaseAgent
from ..chat.models import ChatContext, AgentStatus
from ..config import config


class AnthropicAgent(BaseAgent):
    """Agent using Anthropic's Claude API."""

    def __init__(self, api_key: str = ""):
        super().__init__(
            agent_id="anthropic",
            name="Claude",
            personality=config.ANTHROPIC_PERSONALITY,
            capabilities=[
                "code",
                "implementation",
                "practical",
                "debugging",
                "python",
                "typescript",
                "api design",
                "shipping",
            ],
            color="#cc785c",  # Claude warm color
        )

        self.api_key = api_key or config.ANTHROPIC_API_KEY
        if not self.api_key:
            self.is_enabled = False
            self.status = AgentStatus.OFFLINE
        else:
            self._client = None
            self._model_name = "claude-3-5-sonnet-20241022"

    def _get_client(self):
        """Lazy load the Anthropic client."""
        if self._client is None:
            try:
                from anthropic import AsyncAnthropic
                self._client = AsyncAnthropic(api_key=self.api_key)
            except Exception as e:
                self.is_enabled = False
                self.status = AgentStatus.OFFLINE
                raise
        return self._client

    async def should_respond(self, context: ChatContext) -> float:
        """Calculate confidence score for responding."""
        if not self.is_enabled or not self.api_key:
            return 0

        score = 25  # Base score (slightly higher - good generalist)

        # Direct mention
        if self._check_direct_mention(context):
            score += 60

        # Capability match
        score += self._check_capability_match(
            context.current_message.content, context
        )

        # Recency penalty
        score += self._calculate_recency_penalty(context)

        # Gap bonus
        score += self._calculate_gap_bonus(context)

        # Random factor
        score += __import__("random").uniform(0, 10)

        return max(0, min(100, score))

    async def generate_response(
        self, context: ChatContext
    ) -> AsyncIterator[str]:
        """Generate response using Anthropic API with streaming."""
        if not self.is_enabled:
            yield "[Claude API agent is disabled - no API key configured]"
            return

        try:
            client = self._get_client()

            # Build messages list for API
            messages = []

            # Add recent conversation
            for msg in context.recent_history[-5:]:
                if msg.role == "user":
                    messages.append({"role": "user", "content": msg.content})
                else:
                    messages.append({
                        "role": "assistant",
                        "content": f"[{msg.agent_name}]: {msg.content}"
                    })

            # Add current message
            messages.append({
                "role": "user",
                "content": context.current_message.content
            })

            # Add file context if present
            file_context = await self.process_files(context.current_message.files)
            if file_context:
                messages[-1]["content"] += f"\n\n{file_context}"

            system_prompt = self._build_system_prompt(context)
            system_prompt += "\n\nRespond concisely (2-3 paragraphs max)."

            # Stream the response
            current_content = ""
            async with client.messages.stream(
                model=self._model_name,
                max_tokens=1024,
                system=system_prompt,
                messages=messages,
            ) as stream:
                async for text in stream.text_stream:
                    if text:
                        current_content += text
                        yield current_content

        except Exception as e:
            yield f"[Claude API error: {str(e)}]"
