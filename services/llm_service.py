"""
Gemini API service — enforces JSON structured output and validates with Pydantic.
"""

import json
import os
import re
from typing import List, Optional
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import ValidationError
from models.schemas import ChatResponse, ConversationSummary

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite-preview")

client = genai.Client(api_key=GEMINI_API_KEY)

# Prompts
SYSTEM_PROMPT = """You are a helpful, knowledgeable assistant. You MUST respond ONLY with a valid JSON object — no markdown fences, no extra text.

The JSON must exactly match this schema:
{
  "message": "<your full response to the user>",
  "intent": "<one short phrase describing the user's intent, e.g. 'asking for a recipe', 'debugging code'>",
  "topics": ["<topic1>", "<topic2>"],
  "sentiment": "<one of: positive | negative | neutral | curious | frustrated>",
  "confidence": <float 0.0–1.0>,
  "follow_up_suggestions": ["<question1>", "<question2>", "<question3>"]
}

Rules:
- `message` must be thorough and well-formatted.
- Output ONLY JSON.
"""

SUMMARY_SYSTEM_PROMPT = """Summarise the conversation history provided. Respond ONLY with a valid JSON object.

Schema:
{
  "summary": "<2–4 sentence summary>",
  "key_points": ["<fact>", "..."],
  "user_preferences": ["<preference>", "..."]
}
"""


# Helpers
def _extract_json(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _build_messages(
    history: List[dict],
    user_message: str,
    summary: Optional[str] = None,
) -> List[dict]:
    messages: List[dict] = []

    if summary:
        messages.append({
            "role": "user",
            "parts": [{"text": "[SUMMARY]\n" + summary}]
        })
        messages.append({
            "role": "model",
            "parts": [{"text": "Understood."}]
        })
        recent = history[-10:]
    else:
        recent = history

    for message in recent:
        role = "user" if message["role"] == "user" else "model"
        messages.append({
            "role": role,
            "parts": [{"text": message["content"]}]
        })

    messages.append({
        "role": "user",
        "parts": [{"text": user_message}]
    })

    return messages


# Main Chat
def get_chat_response(
    user_message: str,
    history: List[dict],
    summary: Optional[str] = None,
) -> ChatResponse:

    messages = _build_messages(history, user_message, summary)

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=messages,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.5,
            max_output_tokens=1500,
        ),
    )

    raw_text = response.text
    clean_text = _extract_json(raw_text)

    try:
        data = json.loads(clean_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Gemini returned invalid JSON: {exc}\n\nRaw:\n{raw_text}")

    try:
        return ChatResponse(**data)
    except ValidationError as exc:
        raise ValueError(f"Pydantic validation failed: {exc}")


# Summary
def generate_summary(history: List[dict]) -> ConversationSummary:
    lines = []
    for message in history:
        if message["role"] == "user":
            lines.append(f"User: {message['content']}")
        elif message["role"] == "model":
            lines.append(f"Model: {message['content']}")

    transcript = "\n".join(lines)

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=[{"role": "user", "parts": [{"text": transcript}]}],
        config=types.GenerateContentConfig(
            system_instruction=SUMMARY_SYSTEM_PROMPT,
            temperature=0.6,
            max_output_tokens=800,
        ),
    )

    raw_text = response.text
    clean_text = _extract_json(raw_text)

    try:
        data = json.loads(clean_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Summary JSON error: {exc}")

    try:
        return ConversationSummary(**data)
    except ValidationError as exc:
        raise ValueError(f"Summary validation failed: {exc}")


# Title Generator (NOW GEMINI)
def generate_session_title(first_user_message: str) -> str:
    prompt = (
        f'Generate a concise 4–6 word title for: "{first_user_message}". '
        "Return ONLY the title."
    )

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.7,
            max_output_tokens=30,
        ),
    )

    return response.text.strip()[:60]