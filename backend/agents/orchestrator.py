"""Agent orchestrator that manages natural conversation flow."""
import asyncio
import random
from typing import List, AsyncIterator, Optional, Tuple
from dataclasses import dataclass

from .base import BaseAgent
from ..chat.models import (
    ChatContext,
    Message,
    MessageRole,
    AgentStatus,
    AgentResponse,
)
from ..config import config


@dataclass
class AgentScore:
    """Agent response score."""

    agent: BaseAgent
    score: float
    reason: str = ""


class AgentOrchestrator:
    """Manages which agents respond and in what order.

    Implements the natural conversation flow:
    1. User speaks → all agents score their interest
    2. Highest-scoring agent responds first (streaming)
    3. After response → chime-in window opens
    4. Other agents can chime in if they have something to add
    5. Cycle continues until no one wants to respond
    """

    def __init__(self, agents: List[BaseAgent]):
        self.agents = [a for a in agents if a.is_enabled]
        self._current_context: Optional[ChatContext] = None
        self._active_agent: Optional[BaseAgent] = None
        self._build_on_scores: dict[str, float] = {}  # agent_id -> score

    @property
    def active_agent(self) -> Optional[BaseAgent]:
        """Get the currently responding agent."""
        return self._active_agent

    def get_enabled_agents(self) -> List[BaseAgent]:
        """Get all enabled agents."""
        return [a for a in self.agents if a.is_enabled]

    async def select_first_responder(
        self, context: ChatContext
    ) -> Optional[BaseAgent]:
        """Select the first agent to respond to a user message.

        Returns the highest-scoring agent, or None if no agent wants to respond.
        """
        self._current_context = context
        self._build_on_scores = {}

        scores = await self._score_all_agents(context)

        # Filter by threshold
        qualified = [s for s in scores if s.score >= config.RESPONSE_THRESHOLD]

        if not qualified:
            return None

        # Sort by score descending, with some randomness for variety
        qualified.sort(key=lambda s: s.score + random.uniform(0, 5), reverse=True)

        # Add a small bonus to non-recent speakers for variety
        if context.last_agent_ids:
            for score in qualified:
                if score.agent.id not in context.last_agent_ids:
                    score.score += 5

        qualified.sort(key=lambda s: s.score, reverse=True)

        self._active_agent = qualified[0].agent
        return self._active_agent

    async def select_next_responder(
        self, last_response: str, response_count: int
    ) -> Optional[BaseAgent]:
        """Select the next agent to chime in after a response.

        This is called after each agent response during the chime-in window.
        Returns None if no agent wants to add more.
        """
        if response_count >= config.MAX_RESPONSES_PER_MESSAGE:
            return None

        # Update build-on scores based on what was just said
        await self._update_build_on_scores(last_response)

        # Check if any agent has a high build-on score
        qualified = [
            (agent, score)
            for agent, score in self._build_on_scores.items()
            if score >= config.RESPONSE_THRESHOLD
        ]

        if not qualified:
            return None

        # Exclude the agent that just spoke
        last_agent_id = self._active_agent.id if self._active_agent else None
        qualified = [(a, s) for a, s in qualified if a.id != last_agent_id]

        if not qualified:
            return None

        # Sort by score and pick highest
        qualified.sort(key=lambda x: x[1], reverse=True)
        self._active_agent = qualified[0][0]

        return self._active_agent

    async def _score_all_agents(self, context: ChatContext) -> List[AgentScore]:
        """Get response scores from all agents."""
        scores = []

        for agent in self.get_enabled_agents():
            score = await agent.should_respond(context)
            scores.append(AgentScore(agent=agent, score=score))

        return scores

    async def _update_build_on_scores(self, last_response: str) -> None:
        """Update scores based on what the last agent said.

        Agents accumulate "build-on" points while listening to others.
        """
        if not self._current_context:
            return

        response_lower = last_response.lower()

        for agent in self.get_enabled_agents():
            if agent.id not in self._build_on_scores:
                self._build_on_scores[agent.id] = 20  # Base interest level

            # Bonus for capability match
            score = self._build_on_scores[agent.id]
            score += agent._check_capability_match(
                last_response, self._current_context
            )

            # Check for agreement/disagreement signals
            if any(word in response_lower for word in ["however", "but", "actually"]):
                score += 15  # Something to add to the conversation

            if any(
                word in response_lower
                for word in [agent.name.lower(), "agree", "good point"]
            ):
                score += 10  # Alignment with my perspective

            # Random factor for variety
            score += random.uniform(0, 10)

            self._build_on_scores[agent.id] = score


async def orchestrate_conversation(
    orchestrator: AgentOrchestrator,
    context: ChatContext,
    on_message: callable,  # Callback for streaming messages
    on_status: callable,  # Callback for agent status updates
) -> List[Message]:
    """Orchestrate a full conversation turn.

    Returns all agent messages sent during this turn.
    """
    messages = []
    response_count = 0

    # Select first responder
    first_agent = await orchestrator.select_first_responder(context)

    if not first_agent:
        return messages  # No one wants to respond

    # Generate first response
    agent_message = await stream_agent_response(
        first_agent, context, on_message, on_status
    )
    if agent_message:
        messages.append(agent_message)
        response_count += 1

        # Update context with the response
        context.last_agent_ids.append(first_agent.id)
        context.response_count = response_count
        context.recent_history.append(agent_message)

    # Chime-in window - let other agents respond
    chime_in_attempts = 0
    max_chime_ins = 3  # Prevent infinite loops

    while chime_in_attempts < max_chime_ins:
        # Wait a bit before letting next agent chime in
        await asyncio.sleep(config.CHIME_IN_WINDOW_SECONDS)

        next_agent = await orchestrator.select_next_responder(
            agent_message.content if agent_message else "",
            response_count,
        )

        if not next_agent:
            break  # No one else wants to chime in

        # Update context for the next agent
        context.current_message = Message(
            role=MessageRole.USER,
            content=f"[Continue the discussion. The last message was: {agent_message.content[:200]}...]",
        )

        agent_message = await stream_agent_response(
            next_agent, context, on_message, on_status
        )

        if agent_message:
            messages.append(agent_message)
            response_count += 1
            context.last_agent_ids.append(next_agent.id)
            context.response_count = response_count
            context.recent_history.append(agent_message)
        else:
            chime_in_attempts += 1

    return messages


async def stream_agent_response(
    agent: BaseAgent,
    context: ChatContext,
    on_message: callable,
    on_status: callable,
) -> Optional[Message]:
    """Stream a response from a single agent.

    Returns the complete message when done.
    """
    agent.status = AgentStatus.THINKING
    await on_status(agent.id, agent.status)

    # Small delay for realism
    await asyncio.sleep(0.5)

    agent.status = AgentStatus.TYPING
    await on_status(agent.id, agent.status)

    content_parts = []
    message_id = ""

    try:
        async for chunk in agent.generate_response(context):
            if not chunk:
                continue

            content_parts.append(chunk)

            # Send streaming update
            if not message_id:
                from ..chat.models import Message
                import uuid

                message_id = str(uuid.uuid4())

            await on_message(
                AgentResponse(
                    agent_id=agent.id,
                    agent_name=agent.name,
                    content="".join(content_parts),
                    is_complete=False,
                )
            )

    except Exception as e:
        # Send error message
        await on_message(
            AgentResponse(
                agent_id=agent.id,
                agent_name=agent.name,
                content=f"[Error: {str(e)}]",
                is_complete=True,
                error=str(e),
            )
        )
        agent.status = AgentStatus.IDLE
        await on_status(agent.id, agent.status)
        return None

    # Send final complete message
    from ..chat.models import Message
    import uuid

    full_content = "".join(content_parts)

    message = Message(
        id=message_id or str(uuid.uuid4()),
        role=MessageRole.AGENT,
        agent_id=agent.id,
        agent_name=agent.name,
        content=full_content,
        is_complete=True,
    )

    await on_message(
        AgentResponse(
            agent_id=agent.id,
            agent_name=agent.name,
            content=full_content,
            is_complete=True,
        )
    )

    agent.status = AgentStatus.IDLE
    await on_status(agent.id, agent.status)

    return message
