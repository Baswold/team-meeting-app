"""Configuration management for the Team Meeting App."""
import os
from typing import List
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Application configuration."""

    # FastAPI
    PORT: int = int(os.getenv("PORT", "8000"))
    CORS_ORIGINS: List[str] = os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://localhost:3000"
    ).split(",")

    # API Keys
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")

    # Agent Personalities
    CLAUDE_CLI_PERSONALITY: str = os.getenv(
        "CLAUDE_CLI_PERSONALITY",
        "Senior architect focused on best practices and code quality.",
    )
    GEMINI_PERSONALITY: str = os.getenv(
        "GEMINI_PERSONALITY",
        "Research specialist bringing latest insights and technical depth.",
    )
    ANTHROPIC_PERSONALITY: str = os.getenv(
        "ANTHROPIC_PERSONALITY",
        "Pragmatic engineer focused on shipping working code.",
    )
    OPENAI_PERSONALITY: str = os.getenv(
        "OPENAI_PERSONALITY",
        "Creative thinker exploring alternative approaches and possibilities.",
    )
    OPENROUTER_PERSONALITY: str = os.getenv(
        "OPENROUTER_PERSONALITY",
        "Generalist bringing diverse perspectives from many models.",
    )

    # Conversation Settings
    MAX_RESPONSES_PER_MESSAGE: int = int(os.getenv("MAX_RESPONSES_PER_MESSAGE", "3"))
    CHIME_IN_WINDOW_SECONDS: float = float(os.getenv("CHIME_IN_WINDOW_SECONDS", "3.0"))
    RESPONSE_THRESHOLD: float = float(os.getenv("RESPONSE_THRESHOLD", "40.0"))

    # Storage
    UPLOAD_DIR: str = os.path.join(os.path.dirname(__file__), "uploads")
    SESSION_STORAGE_DIR: str = os.path.join(os.path.dirname(__file__), "storage", "sessions")

    @classmethod
    def init(cls) -> None:
        """Initialize directories."""
        os.makedirs(cls.UPLOAD_DIR, exist_ok=True)
        os.makedirs(cls.SESSION_STORAGE_DIR, exist_ok=True)


config = Config()
