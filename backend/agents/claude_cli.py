"""Claude Code CLI agent - uses headless mode."""
import asyncio
import json
import os
from typing import AsyncIterator

from .base import BaseAgent
from ..chat.models import ChatContext, AgentStatus
from ..config import config


class ClaudeCLIAgent(BaseAgent):
    """Agent that wraps Claude Code CLI in headless mode.

    Uses: claude -p "prompt" --output-format json
    """

    def __init__(self):
        super().__init__(
            agent_id="claude-cli",
            name="Claude (CLI)",
            personality=config.CLAUDE_CLI_PERSONALITY,
            capabilities=[
                "code",
                "architecture",
                "best practices",
                "debugging",
                "refactoring",
                "python",
                "javascript",
                "typescript",
            ],
            color="#d97757",  # Claude orange/brown
        )
        self._check_claude_available()

    def _check_claude_available(self) -> None:
        """Check if claude CLI is available."""
        try:
            import shutil
            if not shutil.which("claude"):
                self.is_enabled = False
                self.status = AgentStatus.OFFLINE
        except Exception:
            self.is_enabled = False
            self.status = AgentStatus.OFFLINE

    async def should_respond(self, context: ChatContext) -> float:
        """Calculate confidence score for responding."""
        if not self.is_enabled:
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
        """Generate response using claude CLI in headless mode."""
        if not self.is_enabled:
            yield "[Claude CLI is not available. Please check it's installed.]"
            return

        # Build the prompt
        system_prompt = self._build_system_prompt(context)
        conversation = await self.build_conversation_context(context)
        file_context = await self.process_files(context.current_message.files)

        prompt = f"""{system_prompt}

{conversation}

{file_context}

Please provide a concise response (2-3 paragraphs max). Be direct and practical."""

        try:
            # Run claude in headless mode
            process = await asyncio.create_subprocess_exec(
                "claude",
                "-p",
                prompt,
                "--output-format",
                "json",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                error_msg = stderr.decode() if stderr else "Unknown error"
                yield f"[Claude CLI error: {error_msg}]"
                return

            # Parse JSON output
            try:
                result = json.loads(stdout.decode())
                content = result.get("response", result.get("output", ""))

                if content:
                    # Stream the content in chunks for visual effect
                    words = content.split()
                    current = ""
                    for word in words:
                        current += word + " "
                        yield current
                        await asyncio.sleep(0.02)
                else:
                    yield "[No response from Claude CLI]"

            except json.JSONDecodeError:
                # Fallback: try to extract text from output
                text = stdout.decode()
                if "Response:" in text:
                    content = text.split("Response:")[-1].strip()
                    yield content
                else:
                    yield text

        except FileNotFoundError:
            yield "[Claude CLI not found. Please install it: https://claude.ai/download]"
            self.is_enabled = False
            self.status = AgentStatus.OFFLINE
        except Exception as e:
            yield f"[Error running Claude CLI: {str(e)}]"

    async def process_files(self, files) -> str:
        """Process uploaded files."""
        if not files:
            return ""

        # For CLI, we'll include file previews in the prompt
        context = await super().process_files(files)
        return f"\n\n[File Context]\n{context}"
