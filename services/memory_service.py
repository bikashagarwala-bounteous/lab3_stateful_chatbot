"""
Memory service — triggers summary compression after every 10 user turns.
"""

from typing import List, Optional
from database import db
from services.llm_service import generate_summary

SUMMARY_EVERY_N_TURNS = 10


def should_summarise(session_id: str) -> bool:
    """Return True if a new summary should be generated for this session."""
    count = db.get_message_count(session_id)
    # Summarise when user+assistant pairs reach multiples of SUMMARY_EVERY_N_TURNS
    # message_count includes both roles, so divide by 2 for turn pairs
    turn_pairs = count // 2
    return turn_pairs > 0 and turn_pairs % SUMMARY_EVERY_N_TURNS == 0


def maybe_update_summary(session_id: str, history: List[dict]) -> Optional[str]:
    """
    Check whether we're at a summary checkpoint; if so, regenerate and store it.

    Returns the new summary string if one was generated, else None.
    """
    if not should_summarise(session_id):
        return None

    try:
        result = generate_summary(history)
        summary_text = result.summary

        if result.key_points:
            summary_text += "\n\nKey points:\n" + "\n".join(
                f"• {kp}" for kp in result.key_points
            )

        if result.user_preferences:
            summary_text += "\n\nUser preferences / constraints:\n" + "\n".join(
                f"• {pref}" for pref in result.user_preferences
            )

        db.update_session_summary(session_id, summary_text)
        return summary_text

    except Exception as exc:
        # Non-fatal — log and continue without crashing
        print(f"[MemoryService] Summary generation failed: {exc}")
        return None


def get_current_summary(session_id: str) -> Optional[str]:
    """Retrieve the latest stored summary for a session."""
    session = db.get_session(session_id)
    if session:
        return session.get("summary")
    return None