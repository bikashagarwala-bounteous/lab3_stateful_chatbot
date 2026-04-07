"""
Utility helpers — formatting, display, misc.
"""

from datetime import datetime
from typing import Optional


def format_timestamp(iso_str: Optional[str]) -> str:
    """Convert ISO UTC timestamp to a human-readable local string."""
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str)
        # Show date if not today
        today = datetime.now().date()
        if dt.date() == today:
            return dt.strftime("%-I:%M %p")
        return dt.strftime("%b %d, %-I:%M %p")
    except Exception:
        return iso_str


def truncate(text: str, max_len: int = 45) -> str:
    """Truncate a string to max_len characters."""
    return text if len(text) <= max_len else text[: max_len - 1] + "…"


def sentiment_emoji(sentiment: str) -> str:
    mapping = {
        "positive": "😊",
        "negative": "😟",
        "neutral": "😐",
        "curious": "🤔",
        "frustrated": "😤",
    }
    return mapping.get(sentiment.lower(), "💬")


def confidence_bar(confidence: float) -> str:
    """Return a simple text confidence bar."""
    filled = round(confidence * 10)
    return "█" * filled + "░" * (10 - filled)