"""
Stateful Chatbot with Structured Output
"""

import streamlit as st

from database import db
from services import llm_service, memory_service
from utils.helpers import format_timestamp, truncate, sentiment_emoji, confidence_bar

# Page config
st.set_page_config(
    page_title="Nexus Chat",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown(
    """
<style>
/* ── Fonts ─────────────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=JetBrains+Mono:wght@300;400;500&display=swap');

/* ── Root palette ───────────────────────────── */
:root {
    --bg:        #0d0e11;
    --surface:   #13151a;
    --border:    #1f2230;
    --accent:    #7c6af7;
    --accent2:   #e86c6c;
    --text:      #e8e9f0;
    --muted:     #6b7280;
    --user-bg:   #1a1c2e;
    --bot-bg:    #13151a;
    --tag-bg:    #1e2035;
}

/* ── Global reset ───────────────────────────── */
html, body, .stApp {
    background-color: var(--bg) !important;
    color: var(--text) !important;
    font-family: 'JetBrains Mono', monospace !important;
}

/* ── Hide default Streamlit chrome ─────────── */
MainMenu, footer { visibility: hidden; }
.stDeployButton { display: none; }

/* ── Sidebar ────────────────────────────────── */
[data-testid="stSidebar"] {
    background-color: var(--surface) !important;
    border-right: 1px solid var(--border) !important;
}

/* ── App title in sidebar ───────────────────── */
.sidebar-title {
    font-family: 'Syne', sans-serif !important;
    font-size: 1.4rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: var(--text);
    padding: 1rem 0 0.25rem;
    line-height: 1;
}
.sidebar-subtitle {
    font-size: 0.65rem;
    color: var(--muted);
    letter-spacing: 0.12em;
    text-transform: uppercase;
    margin-bottom: 1.5rem;
}

/* ── New Chat button ────────────────────────── */
.stButton > button {
    background: linear-gradient(135deg, var(--accent) 0%, #9b8af9 100%) !important;
    color: #fff !important;
    border: none !important;
    border-radius: 6px !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.75rem !important;
    font-weight: 500 !important;
    letter-spacing: 0.05em !important;
    padding: 0.5rem 1rem !important;
    transition: opacity 0.15s !important;
    width: 100% !important;
}
.stButton > button:hover { opacity: 0.85 !important; }

/* ── Session list items ─────────────────────── */
.session-item {
    display: flex;
    flex-direction: column;
    padding: 0.65rem 0.75rem;
    margin: 0.2rem 0;
    border-radius: 6px;
    border: 1px solid transparent;
    cursor: pointer;
    transition: background 0.15s, border-color 0.15s;
    background: transparent;
}
.session-item:hover { background: var(--border); }
.session-item.active {
    background: var(--user-bg);
    border-color: var(--accent);
}
.session-title {
    font-size: 0.75rem;
    font-weight: 500;
    color: var(--text);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.session-meta {
    font-size: 0.6rem;
    color: var(--muted);
    margin-top: 0.2rem;
}

/* ── Main header ────────────────────────────── */
.main-header {
    font-family: 'Syne', sans-serif !important;
    font-size: 1.6rem;
    font-weight: 800;
    color: var(--text);
    letter-spacing: -0.03em;
    border-bottom: 1px solid var(--border);
    padding-bottom: 0.75rem;
    margin-bottom: 1.5rem;
}
.main-header span { color: var(--accent); }

/* ── Chat messages ──────────────────────────── */
.chat-wrap { max-width: 780px; margin: 0 auto; }

.msg-user, .msg-bot {
    padding: 0.9rem 1.1rem;
    border-radius: 8px;
    margin-bottom: 0.75rem;
    line-height: 1.6;
    font-size: 0.82rem;
}
.msg-user {
    background: var(--user-bg);
    border: 1px solid var(--border);
    border-left: 3px solid var(--accent);
    margin-left: 3rem;
}
.msg-bot {
    background: var(--bot-bg);
    border: 1px solid var(--border);
    border-left: 3px solid var(--accent2);
    margin-right: 3rem;
}
.msg-role {
    font-size: 0.6rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--muted);
    margin-bottom: 0.4rem;
}
.msg-content {
    color: var(--text);
    white-space: pre-wrap;
}

/* ── Metadata tags ──────────────────────────── */
.meta-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.3rem;
    margin-top: 0.6rem;
    padding-top: 0.5rem;
    border-top: 1px solid var(--border);
}
.tag {
    font-size: 0.58rem;
    background: var(--tag-bg);
    color: var(--muted);
    border: 1px solid var(--border);
    border-radius: 4px;
    padding: 0.15rem 0.45rem;
    letter-spacing: 0.06em;
}
.tag.intent { border-color: var(--accent); color: var(--accent); }
.tag.topic  { border-color: #2d3748; }
.tag.conf   { border-color: #2d5a3d; color: #6fcf97; }
.tag.senti  { border-color: #3d2d1e; color: #f6ad55; }

/* ── Follow-up chips ────────────────────────── */
.followup-section {
    margin-top: 0.6rem;
    font-size: 0.62rem;
    color: var(--muted);
}
.followup-chip {
    display: inline-block;
    background: var(--tag-bg);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 0.2rem 0.6rem;
    margin: 0.15rem 0.15rem 0 0;
    color: var(--text);
    font-size: 0.62rem;
    cursor: pointer;
}

/* ── Summary notice ─────────────────────────── */
.summary-notice {
    background: linear-gradient(90deg, #1a1c2e, #0d0e11);
    border: 1px dashed var(--accent);
    border-radius: 6px;
    padding: 0.6rem 0.9rem;
    font-size: 0.65rem;
    color: var(--accent);
    margin: 0.75rem 0;
    letter-spacing: 0.04em;
}

/* ── Chat input ─────────────────────────────── */
[data-testid="stChatInput"] {
    border-top: 1px solid var(--border) !important;
    background: var(--surface) !important;
}
[data-testid="stChatInput"] textarea {
    background: var(--surface) !important;
    color: var(--text) !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.8rem !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
}

/* ── Welcome screen ─────────────────────────── */
.welcome {
    text-align: center;
    padding: 4rem 2rem;
    color: var(--muted);
}
.welcome h2 {
    font-family: 'Syne', sans-serif !important;
    font-size: 2rem;
    font-weight: 800;
    color: var(--text);
    letter-spacing: -0.04em;
}
.welcome p { font-size: 0.75rem; margin-top: 0.5rem; }

/* ── Scrollbar ──────────────────────────────── */
::-webkit-scrollbar { width: 4px; height: 4px; }
::-webkit-scrollbar-track { background: var(--bg); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 2px; }
</style>
""",
    unsafe_allow_html=True,
)

# Initialise DB & session state
db.init_db()

if "active_session" not in st.session_state:
    st.session_state.active_session = None
if "rerun_flag" not in st.session_state:
    st.session_state.rerun_flag = False


# Sidebar
with st.sidebar:
    st.markdown('<div class="sidebar-title">◈ Nexus</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sidebar-subtitle">Structured AI Chat</div>', unsafe_allow_html=True
    )

    if st.button("＋  New Conversation"):
        session_id = db.create_session()
        st.session_state.active_session = session_id
        st.rerun()

    st.markdown("---")
    st.markdown(
        '<div style="font-size:0.6rem;letter-spacing:0.12em;text-transform:uppercase;color:#6b7280;margin-bottom:0.5rem;">History</div>',
        unsafe_allow_html=True,
    )

    sessions = db.get_all_sessions()
    if not sessions:
        st.markdown(
            '<div style="font-size:0.68rem;color:#6b7280;padding:0.5rem 0;">No conversations yet.</div>',
            unsafe_allow_html=True,
        )
    else:
        for session in sessions:
            is_active = session["session_id"] == st.session_state.active_session
            css_class = "session-item active" if is_active else "session-item"
            label = truncate(session["title"], 38)
            meta = f"{session['message_count']} msgs · {format_timestamp(session['updated_at'])}"

            col1, col2 = st.columns([5, 1])
            with col1:
                if st.button(
                    f"{'▸ ' if is_active else ''}{label}",
                    key=f"sess_{session['session_id']}",
                    use_container_width=True,
                    help=session["title"],
                ):
                    st.session_state.active_session = session["session_id"]
                    st.rerun()
            with col2:
                if st.button("🗑", key=f"del_{session['session_id']}", help="Delete"):
                    db.delete_session(session["session_id"])
                    if st.session_state.active_session == session["session_id"]:
                        st.session_state.active_session = None
                    st.rerun()


# Main area
st.markdown(
    '<div class="main-header">Nexus <span>Chat</span></div>', unsafe_allow_html=True
)

active_session = st.session_state.active_session

if not active_session:
    st.markdown(
        """
        <div class="welcome">
            <h2>◈ Start a conversation</h2>
            <p>Click <strong>+ New Conversation</strong> in the sidebar to begin.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    messages = db.get_messages(active_session)
    session_info = db.get_session(active_session)
    summary = session_info.get("summary") if session_info else None

    # Render message history
    st.markdown('<div class="chat-wrap">', unsafe_allow_html=True)

    if summary:
        st.markdown(
            f'<div class="summary-notice">⚡ Memory compressed · context summarised after 10 turns</div>',
            unsafe_allow_html=True,
        )

    if not messages:
        st.markdown(
            '<div style="color:#6b7280;font-size:0.75rem;padding:1rem 0;">Send a message to start chatting…</div>',
            unsafe_allow_html=True,
        )

    for msg in messages:
        if msg["role"] == "user":
            st.markdown(
                f"""
                <div class="msg-user">
                    <div class="msg-role">You</div>
                    <div class="msg-content">{msg['content']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        elif msg["role"] == "model":
            sd = msg.get("structured_data") or {}
            intent = sd.get("intent", "")
            topics = sd.get("topics", [])
            sentiment = sd.get("sentiment", "neutral")
            confidence = sd.get("confidence", 1.0)
            follow_ups = sd.get("follow_up_suggestions", [])

            # Build tag HTML
            tags_html = ""
            if intent:
                tags_html += f'<span class="tag intent">⚡ {intent}</span>'
            for topic in topics:
                tags_html += f'<span class="tag topic">{topic}</span>'
            tags_html += f'<span class="tag senti">{sentiment_emoji(sentiment)} {sentiment}</span>'
            tags_html += f'<span class="tag conf">▓ {round(confidence*100)}%</span>'

            # Follow-up chips
            chips_html = ""
            if follow_ups:
                chips_html = '<div class="followup-section">Suggestions: '
                for fu in follow_ups:
                    chips_html += f'<span class="followup-chip">{fu}</span>'
                chips_html += "</div>"

            st.markdown(
                f"""
                <div class="msg-bot">
                    <div class="msg-role">Nexus ◈</div>
                    <div class="msg-content">{msg['content']}</div>
                    <div class="meta-row">{tags_html}</div>
                    {chips_html}
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("</div>", unsafe_allow_html=True)

    # Chat input
    user_input = st.chat_input("Type a message…", key="chat_input")

    if user_input and user_input.strip():
        user_text = user_input.strip()

        # Save user message
        db.save_message(active_session, "user", user_text)

        # Auto-title on first message
        fresh_messages = db.get_messages(active_session)
        if len([message for message in fresh_messages if message["role"] == "user"]) == 1:
            try:
                title = llm_service.generate_session_title(user_text)
                db.update_session_title(active_session, title)
            except Exception:
                db.update_session_title(active_session, truncate(user_text, 40))

        # Get updated history & summary
        history = db.get_messages(active_session)
        current_summary = memory_service.get_current_summary(active_session)

        # Call LLM
        with st.spinner("Thinking…"):
            try:
                response = llm_service.get_chat_response(
                    user_text, history, current_summary
                )
                # Save assistant message with structured metadata
                db.save_message(
                    active_session,
                    "model",
                    response.message,
                    structured_data=response.model_dump(),
                )

                # Maybe update memory summary
                updated_history = db.get_messages(active_session)
                memory_service.maybe_update_summary(active_session, updated_history)

            except Exception as exc:
                st.error(f"Error: {exc}")

        st.rerun()