"""
Pydantic models for structured chatbot responses and data validation.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


class MessageRole(str, Enum):
    USER = "user"
    MODEL = "model"
    SYSTEM = "system"


class SentimentType(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    CURIOUS = "curious"
    FRUSTRATED = "frustrated"


class ChatResponse(BaseModel):
    """Structured response from LLM — validated via Pydantic."""

    message: str = Field(..., description="The assistant's response text")
    intent: str = Field(..., description="Detected intent of the user's message")
    topics: List[str] = Field(
        default_factory=list, description="Key topics discussed in this turn"
    )
    sentiment: SentimentType = Field(
        default=SentimentType.NEUTRAL,
        description="Detected sentiment of the user's message",
    )
    confidence: float = Field(
        default=1.0, ge=0.0, le=1.0, description="Response confidence score (0–1)"
    )
    follow_up_suggestions: List[str] = Field(
        default_factory=list,
        description="Up to 3 short suggested follow-up questions",
    )

    @field_validator("topics")
    @classmethod
    def limit_topics(cls, v: List[str]) -> List[str]:
        return v[:6]

    @field_validator("follow_up_suggestions")
    @classmethod
    def limit_suggestions(cls, v: List[str]) -> List[str]:
        return v[:3]

    @field_validator("message")
    @classmethod
    def message_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("message cannot be empty")
        return v.strip()


class ConversationSummary(BaseModel):
    """Summary generated after every 10 turns to compress context."""

    summary: str = Field(..., description="Concise summary of the conversation so far")
    key_points: List[str] = Field(
        default_factory=list, description="Bullet-point key facts established"
    )
    user_preferences: List[str] = Field(
        default_factory=list,
        description="Any user preferences or constraints identified",
    )


class Message(BaseModel):
    """A single chat message stored in the database."""

    id: Optional[int] = None
    session_id: str
    role: MessageRole
    content: str
    structured_data: Optional[dict] = None
    created_at: Optional[datetime] = None


class ConversationSession(BaseModel):
    """A conversation session stored in the database."""

    id: Optional[int] = None
    session_id: str
    title: str
    summary: Optional[str] = None
    message_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None