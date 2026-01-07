"""Gemini API agent."""
import asyncio
import os
from typing import AsyncIterator

from .base import BaseAgent
from ..chat.models import ChatContext, AgentStatus
from ..config import config


class GeminiAgent(BaseAgent):
    """Agent using Google's Gemini API."""

    def __init__(self, api_key: str = ""):
        super().__init__(
            agent_id="gemini",
            name="Gemini",
            personality=config.GEMINI_PERSONALITY,
            capabilities=[
                "research",
                "technical depth",
                "architecture",
                "apis",
                "google",
                "documentation",
                "analysis",
            ],
            color="#4285f4",  # Google blue
        )

        self.api_key = api_key or config.GEMINI_API_KEY
        if not self.api_key:
            self.is_enabled = False
            self.status = AgentStatus.OFFLINE
        else:
            self._client = None
            self._model_name = "gemini-2.0-flash-exp"  # Fast model for chat

    def _get_client(self):
        """Lazy load the Gemini client."""
        if self._client is None:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                self._client = genai.GenerativeModel(self._model_name)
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
        """Generate response using Gemini API."""
        if not self.is_enabled:
            yield "[Gemini agent is disabled - no API key configured]"
            return

        try:
            import google.generativeai as genai

            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel(self._model_name)

            # Build the prompt
            system_prompt = self._build_system_prompt(context)
            conversation = await self.build_conversation_context(context)
            file_context = await self.process_files(context.current_message.files)

            full_prompt = f"""{system_prompt}

{conversation}

{file_context}

Respond concisely (2-3 paragraphs max)."""

            # Generate with streaming
            response = await asyncio.to_thread(
                model.generate_content, full_prompt, stream=True
            )

            current_content = ""
            for chunk in response:
                if chunk.text:
                    current_content += chunk.text
                    yield current_content

        except Exception as e:
            yield f"[Gemini error: {str(e)}]"
