"""OpenAI API agent."""
import asyncio
from typing import AsyncIterator

from .base import BaseAgent
from ..chat.models import ChatContext, AgentStatus
from ..config import config


class OpenAIAgent(BaseAgent):
    """Agent using OpenAI's API (GPT-4, etc)."""

    def __init__(self, api_key: str = ""):
        super().__init__(
            agent_id="openai",
            name="GPT",
            personality=config.OPENAI_PERSONALITY,
            capabilities=[
                "creative",
                "brainstorming",
                "alternatives",
                "ideas",
                "design",
                "ux",
                "exploration",
            ],
            color="#10a37f",  # OpenAI green
        )

        self.api_key = api_key or config.OPENAI_API_KEY
        if not self.api_key:
            self.is_enabled = False
            self.status = AgentStatus.OFFLINE
        else:
            self._client = None
            self._model_name = "gpt-4o-mini"  # Fast and cost-effective

    def _get_client(self):
        """Lazy load the OpenAI client."""
        if self._client is None:
            try:
                from openai import AsyncOpenAI
                self._client = AsyncOpenAI(api_key=self.api_key)
            except Exception as e:
                self.is_enabled = False
                self.status = AgentStatus.OFFLINE
                raise
        return self._client

    async def should_respond(self, context: ChatContext) -> float:
        """Calculate confidence score for responding."""
        if not self.is_enabled or not self.api_key:
            return 0

        score = 20  # Base score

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
        """Generate response using OpenAI API with streaming."""
        if not self.is_enabled:
            yield "[GPT agent is disabled - no API key configured]"
            return

        try:
            client = self._get_client()

            # Build messages list
            messages = [{"role": "system", "content": self._build_system_prompt(context)}]

            # Add recent conversation
            for msg in context.recent_history[-5:]:
                if msg.role == "user":
                    messages.append({"role": "user", "content": msg.content})
                else:
                    messages.append({
                        "role": "assistant",
                        "content": f"[{msg.agent_name}]: {msg.content}",
                        "name": msg.agent_id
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
            yield f"[GPT error: {str(e)}]"
