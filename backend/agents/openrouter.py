"""OpenRouter API agent - access to many models."""
import asyncio
from typing import AsyncIterator

from .base import BaseAgent
from ..chat.models import ChatContext, AgentStatus
from ..config import config


class OpenRouterAgent(BaseAgent):
    """Agent using OpenRouter to access diverse models."""

    def __init__(self, api_key: str = ""):
        super().__init__(
            agent_id="openrouter",
            name="Assistant",
            personality=config.OPENROUTER_PERSONALITY,
            capabilities=[
                "general",
                "diverse",
                "perspectives",
                "research",
                "analysis",
                "synthesis",
            ],
            color="#8b5cf6",  # Purple
        )

        self.api_key = api_key or config.OPENROUTER_API_KEY
        if not self.api_key:
            self.is_enabled = False
            self.status = AgentStatus.OFFLINE
        else:
            self._client = None
            # Use a good general model from OpenRouter
            self._model_name = "anthropic/claude-3.5-sonnet:beta"

    def _get_client(self):
        """Lazy load the OpenAI-compatible client."""
        if self._client is None:
            try:
                from openai import AsyncOpenAI
                self._client = AsyncOpenAI(
                    api_key=self.api_key,
                    base_url="https://openrouter.ai/api/v1",
                )
            except Exception as e:
                self.is_enabled = False
                self.status = AgentStatus.OFFLINE
                raise
        return self._client

    async def should_respond(self, context: ChatContext) -> float:
        """Calculate confidence score for responding."""
        if not self.is_enabled or not self.api_key:
            return 0

        score = 15  # Base score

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
        """Generate response using OpenRouter API."""
        if not self.is_enabled:
            yield "[Assistant is disabled - no API key configured]"
            return

        try:
            client = self._get_client()

            # Build messages
            messages = [{"role": "system", "content": self._build_system_prompt(context)}]

            # Add recent conversation
            for msg in context.recent_history[-5:]:
                if msg.role == "user":
                    messages.append({"role": "user", "content": msg.content})
                else:
                    messages.append({
                        "role": "assistant",
                        "content": f"[{msg.agent_name}]: {msg.content}",
                    })

            # Add current message
            content = context.current_message.content
            file_context = await self.process_files(context.current_message.files)
            if file_context:
                content += f"\n\n{file_context}"

            messages.append({
                "role": "user",
                "content": content + "\n\nRespond concisely (2-3 paragraphs max)."
            })

            # Stream the response
            current_content = ""
            stream = await client.chat.completions.create(
                model=self._model_name,
                messages=messages,
                max_tokens=1024,
                stream=True,
            )

            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    current_content += chunk.choices[0].delta.content
                    yield current_content

        except Exception as e:
            yield f"[Assistant error: {str(e)}]"
