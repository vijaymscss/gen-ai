import streamlit as st
import requests

# ==================================================
# CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="TN Agri Schemes Portal",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="collapsed",
)

API_URL = "http://127.0.0.1:8000/chat"

# ==================================================
# SESSION STATE
# ==================================================

defaults = {
    "messages": [],
    "search_mode": "combined",
    "language": "English",
    "pending_question": None,
    "top_k": 5,
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ==================================================
# MODERN CSS
# ==================================================

st.markdown(
"""<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
    --emerald: #059669;
    --emerald-dark: #064e3b;
    --emerald-soft: #ecfdf5;
    --slate-900: #0f172a;
    --slate-600: #475569;
}

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
}

.stApp {
    background:
        radial-gradient(circle at 8% 8%, rgba(167, 243, 208, 0.35), transparent 36%),
        radial-gradient(circle at 92% 12%, rgba(186, 230, 253, 0.35), transparent 36%),
        linear-gradient(180deg, #f8fafc 0%, #f0fdf4 100%);
}

header[data-testid="stHeader"] {
    background: transparent;
}

.block-container {
    max-width: 1140px;
    padding: 1.5rem 2rem 3rem;
}

/* TOP BAR */
.top-bar {
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 10px 0 6px;
}

.brand-icon {
    width: 46px;
    height: 46px;
    border-radius: 14px;
    background: linear-gradient(135deg, #059669, #047857);
    color: #ffffff;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 22px;
    box-shadow: 0 8px 20px rgba(5, 150, 105, 0.25);
    flex-shrink: 0;
}

.portal-kicker {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #059669;
}

.portal-title {
    color: var(--slate-900);
    font-size: 24px;
    font-weight: 800;
    letter-spacing: -0.025em;
    line-height: 1.2;
}

.portal-subtitle {
    color: var(--slate-600);
    font-size: 13px;
    font-weight: 500;
}

/* HERO */
.hero-card {
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.94), rgba(236, 253, 245, 0.9));
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    border: 1px solid rgba(16, 185, 129, 0.2);
    border-radius: 24px;
    padding: 32px 36px;
    margin: 14px 0 26px;
    box-shadow: 0 20px 44px -16px rgba(6, 78, 59, 0.1);
}

.hero-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    color: #ffffff;
    background: linear-gradient(135deg, #059669, #047857);
    padding: 6px 15px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.04em;
    box-shadow: 0 4px 12px rgba(5, 150, 105, 0.25);
}

.hero-title {
    font-size: 34px;
    color: var(--slate-900);
    font-weight: 800;
    letter-spacing: -0.03em;
    margin: 14px 0 8px;
}

.hero-desc {
    color: #334155;
    font-size: 15px;
    line-height: 1.65;
    margin: 0 0 10px;
}

.hero-ta {
    color: #065f46;
    font-size: 14px;
    font-weight: 500;
    margin: 0;
}

/* SECTION HEADINGS */
.section-heading {
    color: var(--slate-900);
    font-size: 16px;
    font-weight: 700;
    letter-spacing: -0.01em;
    margin: 18px 0 10px;
}

/* BUTTONS */
div.stButton > button {
    border-radius: 16px !important;
    border: 1px solid rgba(148, 163, 184, 0.28) !important;
    background: rgba(255, 255, 255, 0.92) !important;
    color: var(--slate-900) !important;
    font-weight: 600 !important;
    padding: 0.85rem 1rem !important;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04) !important;
    transition: all 0.2s ease !important;
}

div.stButton > button:hover {
    border-color: #10b981 !important;
    background: #ecfdf5 !important;
    color: #065f46 !important;
    transform: translateY(-2px);
    box-shadow: 0 10px 24px rgba(5, 150, 105, 0.12) !important;
}

/* CHAT MESSAGES */
[data-testid="stChatMessage"] {
    background: rgba(255, 255, 255, 0.9) !important;
    border: 1px solid rgba(226, 232, 240, 0.9) !important;
    border-radius: 18px !important;
    padding: 1rem 1.25rem !important;
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.03) !important;
}

/* FOOTER */
.footer-box {
    margin-top: 28px;
    padding: 20px 24px;
    border-radius: 18px;
    background: rgba(255, 255, 255, 0.72);
    border: 1px solid rgba(16, 185, 129, 0.15);
    text-align: center;
    color: var(--slate-600);
    font-size: 13px;
}

.footer-brand {
    font-weight: 700;
    color: #065f46;
    font-size: 14px;
    margin-bottom: 6px;
}
</style>""",
    unsafe_allow_html=True,
)

# ==================================================
# TOP HEADER
# ==================================================

header_col, lang_col = st.columns([5, 1])

with header_col:
    st.markdown(
"""<div class="top-bar">
<div class="brand-icon">🌱</div>
<div>
<div class="portal-kicker">Government of Tamil Nadu</div>
<div class="portal-title">TN Agri Schemes Portal</div>
<div class="portal-subtitle">Empowering Farmers, Enriching Tamil Nadu</div>
</div>
</div>""",
        unsafe_allow_html=True,
    )

with lang_col:
    st.session_state.language = st.selectbox(
        "Language",
        ["English", "தமிழ்"],
        index=0 if st.session_state.language == "English" else 1,
        label_visibility="collapsed",
    )

# ==================================================
# HERO SECTION
# ==================================================

st.markdown(
"""<div class="hero-card">
<div class="hero-badge">🌱 TN AGRI AI ASSISTANT</div>
<div class="hero-title">Vanakkam! 👋</div>
<p class="hero-desc">
Your intelligent agricultural schemes assistant. Ask anything about Tamil Nadu agriculture schemes, subsidies, eligibility, benefits, and application procedures.
</p>
<p class="hero-ta">
<b>வணக்கம்!</b> தமிழ்நாடு வேளாண்மைத் திட்டங்கள் தொடர்பான உங்கள் கேள்விகளுக்கு இங்கே பதில் பெறுங்கள்.
</p>
</div>""",
    unsafe_allow_html=True,
)


# ==================================================
# RETRIEVAL MODE & SETTINGS
# ==================================================

st.markdown('<div class="section-heading">🔍 Search Mode</div>', unsafe_allow_html=True)

mode_labels = {
    "Combined Hybrid": "combined",
    "FAISS + BM25": "traditional",
    "Neo4j Graph": "graph",
}

mode_col, settings_col = st.columns([3, 2])

with mode_col:
    selected_mode = st.radio(
        "Retrieval mode",
        list(mode_labels.keys()),
        index=list(mode_labels.values()).index(st.session_state.search_mode),
        horizontal=True,
        label_visibility="collapsed",
    )
    st.session_state.search_mode = mode_labels[selected_mode]

with settings_col:
    with st.expander("⚙️ Advanced Settings"):
        st.session_state.top_k = st.slider(
            "Retrieved documents",
            min_value=1,
            max_value=10,
            value=st.session_state.top_k,
        )

# ==================================================
# CHAT HISTORY
# ==================================================

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander("📚 View Sources"):
                for source in msg["sources"]:
                    st.write(source)

# ==================================================
# API CALL HELPER
# ==================================================


def get_answer(question: str):
    payload = {
        "question": question,
        "search_mode": st.session_state.search_mode,
        "top_k": st.session_state.top_k,
    }
    try:
        response = requests.post(API_URL, json=payload, timeout=180)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectionError:
        st.error("Cannot connect to the FastAPI server. Please check whether the backend is running.")
    except requests.exceptions.Timeout:
        st.error("The request timed out. Please try again.")
    except requests.exceptions.RequestException as error:
        st.error(f"API Error: {error}")
    return None


# ==================================================
# PROCESS USER QUERY
# ==================================================

user_input = st.chat_input(
    "Ask about schemes, subsidies, eligibility... / உங்கள் கேள்வியை கேளுங்கள்..."
)

active_question = user_input or st.session_state.pending_question
if st.session_state.pending_question:
    st.session_state.pending_question = None

if active_question:
    st.session_state.messages.append({"role": "user", "content": active_question})
    with st.chat_message("user"):
        st.markdown(active_question)

    with st.chat_message("assistant"):
        with st.spinner("🌱 Searching agricultural schemes..."):
            result = get_answer(active_question)
            if result:
                answer = result.get("answer", "No answer was generated.")
                sources = result.get("sources", [])
                st.markdown(answer)
                if sources:
                    with st.expander("📚 View Sources"):
                        for source in sources:
                            st.write(source)
                st.session_state.messages.append(
                    {"role": "assistant", "content": answer, "sources": sources}
                )

# ==================================================
# SUGGESTED QUESTIONS
# ==================================================

st.markdown("**✨ Try asking:**")
suggestions = [
    "Am I eligible for a scheme?",
    "What is the subsidy amount?",
    "How do I apply?",
]

s_cols = st.columns(3)
for col, suggestion in zip(s_cols, suggestions):
    with col:
        if st.button(f"✨ {suggestion}", key=f"suggest_{suggestion}", use_container_width=True):
            st.session_state.pending_question = suggestion
            st.rerun()

# ==================================================
# CLEAR & FOOTER
# ==================================================

if st.session_state.messages:
    if st.button("🗑️ Clear Conversation"):
        st.session_state.messages = []
        st.rerun()

# st.markdown(
# """<div class="footer-box">
# <div class="footer-brand">🌾 Namma Vivasayam... Namma Valarchi...</div>
# <div>This AI Assistant provides information about Tamil Nadu agricultural schemes. For official confirmation, contact the concerned department.</div>
# <div style="margin-top:6px; font-size:12px; color:#64748b;">Powered by AI · Traditional RAG · Knowledge Graph RAG</div>
# </div>""",
#     unsafe_allow_html=True,
# )
