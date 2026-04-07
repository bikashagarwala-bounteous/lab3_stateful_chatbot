# ◈ Nexus Chat — Stateful Chatbot with Structured Output

A chatbot built with **Streamlit + Gemini API** that maintains full conversation history, compresses long threads with automatic summaries, forces structured JSON responses, and validates every response with **Pydantic**.

---

## Features

| Feature | Detail |
|---|---|
| **Conversation History** | Full SQLite-backed persistence across sessions |
| **Summary Memory** | Context auto-compressed into a summary after every 10 turns |
| **Structured JSON Output** | Gemini is system-prompted to return only valid JSON |
| **Pydantic Validation** | Every response validated against `ChatResponse` schema |
| **Metadata Display** | Intent, topics, sentiment, confidence shown per message |
| **Left Sidebar** | Navigate, rename (auto-titled), and delete past conversations |
| **SQLite Storage** | Lightweight, zero-config, file-based persistence |

---

## Project Structure

```
chatbot_app/
│
├── app.py                      # Streamlit UI entry point
│
├── models/
│   ├── __init__.py
│   └── schemas.py              # Pydantic models (ChatResponse, ConversationSummary, …)
│
├── services/
│   ├── __init__.py
│   ├── llm_service.py          # Gemini API calls, JSON enforcement, summary generation
│   └── memory_service.py       # Summary trigger logic (every 10 turns)
│
├── database/
│   ├── __init__.py
│   └── db.py                   # SQLite CRUD — sessions and messages
│
├── utils/
│   ├── __init__.py
│   └── helpers.py              # Formatting utilities
│
├── requirements.txt
└── README.md
```

---

## Quickstart

### 1. Clone / copy the project

```bash
cd lab3_stateful_chatbot
```

### 2. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install streamlit google-genai python-dotenv pydantic
```

### 4. Set your Gemini API key and Model in .env

```
GEMINI_API_KEY=AIza..
GEMINI_MODEL=gemini-3.1-flash-lite-preview
```

### 5. Run the app

```bash
streamlit run app.py
```

The app will open at **http://localhost:8501**.

---

## Architecture

### Forced JSON Output

Gemini is instructed via a strict system prompt to return **only** a JSON object conforming to this schema:

```json
{
  "message": "The assistant's response text",
  "intent": "Short phrase (e.g. 'asking for a recipe')",
  "topics": ["topic1", "topic2"],
  "sentiment": "neutral | positive | negative | curious | frustrated",
  "confidence": 0.95,
  "follow_up_suggestions": ["Q1?", "Q2?", "Q3?"]
}
```

The service strips any accidental markdown fences and parses with `json.loads`, then validates with Pydantic before returning.

### Pydantic Models

```python
class ChatResponse(BaseModel):
    message: str
    intent: str
    topics: List[str]           # limited to 6
    sentiment: SentimentType    # enum-validated
    confidence: float           # 0.0–1.0, ge/le enforced
    follow_up_suggestions: List[str]  # limited to 3
```

Custom validators truncate oversized lists and reject empty messages.

### Summary Memory (after 10 turns)

Every 10 user+assistant turn pairs, `MemoryService.maybe_update_summary()` calls `generate_summary()`, which asks Gemini to produce:

```json
{
  "summary": "Narrative summary of what was discussed",
  "key_points": ["fact or decision"],
  "user_preferences": ["constraint or preference revealed"]
}
```

This is stored in the `sessions.summary` column and injected as a synthetic first message on subsequent calls, allowing long conversations without hitting context limits.

### Database Schema

```sql
CREATE TABLE sessions (
    id            INTEGER PRIMARY KEY,
    session_id    TEXT    UNIQUE NOT NULL,
    title         TEXT    NOT NULL,
    summary       TEXT,                 -- updated every 10 turns
    message_count INTEGER DEFAULT 0,
    created_at    TEXT,
    updated_at    TEXT
);

CREATE TABLE messages (
    id              INTEGER PRIMARY KEY,
    session_id      TEXT NOT NULL,
    role            TEXT CHECK(role IN ('user','assistant','system')),
    content         TEXT NOT NULL,
    structured_data TEXT,              -- JSON blob of ChatResponse fields
    created_at      TEXT,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);
```

---



## Extending the App

**Change summary frequency** — edit `SUMMARY_EVERY_N_TURNS` in `services/memory_service.py`.

**Add more structured fields** — extend `ChatResponse` in `models/schemas.py` and update the system prompt in `services/llm_service.py`.

**Export conversations** — add a button that queries `db.get_messages(session_id)` and writes a Markdown or PDF file.

---

## License

MIT