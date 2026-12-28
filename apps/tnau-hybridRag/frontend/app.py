
import streamlit as st
import requests

# ==================================================
# CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="TN Agri Schemes Portal",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="collapsed"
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
    "top_k": 5
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ==================================================
# CSS
# ==================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --green: #087b32;
    --dark-green: #075c28;
    --light-green: #eaf8e9;
    --text: #183b24;
}

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: linear-gradient(
        180deg,
        #eaf7ff 0%,
        #f6fff2 42%,
        #e8f8e4 100%
    );
}

header[data-testid="stHeader"] {
    background: transparent;
}

.block-container {
    max-width: 1250px;
    padding: 1.5rem 2rem 2rem;
}

/* HEADER */

.portal-title {
    color: var(--dark-green);
    font-size: 27px;
    font-weight: 800;
    line-height: 1.2;
}

.portal-subtitle {
    color: #52705a;
    font-size: 13px;
    margin-top: 5px;
}

/* HERO */

.hero {
    background:
        linear-gradient(
            90deg,
            rgba(232, 249, 235, 0.98),
            rgba(255, 255, 255, 0.90)
        );
    border: 1px solid #d3e9d3;
    border-radius: 28px;
    padding: 36px;
    margin: 24px 0;
    box-shadow: 0 10px 30px rgba(30, 90, 40, 0.08);
}

.hero-tag {
    display: inline-block;
    color: white;
    background: var(--green);
    padding: 9px 18px;
    border-radius: 30px;
    font-size: 13px;
    font-weight: 700;
}

.hero h1 {
    font-size: 38px;
    color: var(--dark-green);
    font-weight: 800;
    margin: 15px 0 10px;
}

.hero p {
    font-size: 16px;
    color: #3e5945;
    line-height: 1.8;
}

/* SECTION TITLES */

.section-heading {
    font-size: 23px;
    font-weight: 800;
    color: var(--dark-green);
    margin: 28px 0 16px;
}

/* QUICK ACTION CARDS */

div.stButton > button {
    border: 1px solid #d9eadb;
    background: white;
    color: #174c27;
    border-radius: 18px;
    min-height: 105px;
    font-weight: 700;
    font-size: 15px;
    box-shadow: 0 5px 15px rgba(25, 90, 40, 0.06);
    transition: all .2s ease;
}

div.stButton > button:hover {
    border-color: #138b3a;
    background: #f2fff3;
    color: #087b32;
    transform: translateY(-3px);
}

/* RETRIEVAL MODE */

div[role="radiogroup"] {
    display: flex;
    gap: 10px;
    background: #e8f5e8;
    border: 1px solid #d6e9d6;
    border-radius: 16px;
    padding: 9px;
}

div[role="radiogroup"] label {
    flex: 1;
    justify-content: center;
    background: white;
    border: 1px solid #d8e9d8;
    border-radius: 12px;
    padding: 12px 8px;
    font-weight: 700;
}

div[role="radiogroup"] label:has(input:checked) {
    background: #087b32;
    color: white;
    border-color: #087b32;
}

/* CHAT */

div[data-testid="stChatMessage"] {
    background: rgba(255,255,255,0.85);
    border: 1px solid #e0eee0;
    border-radius: 18px;
    padding: 14px;
    margin-bottom: 12px;
}

div[data-testid="stChatInput"] {
    border: 2px solid #d7ead7;
    border-radius: 22px;
    background: white;
}

/* SUGGESTED QUESTIONS */

div[data-testid="stChatInput"] textarea {
    font-size: 15px;
}

/* FOOTER */

.footer {
    text-align: center;
    color: #526c55;
    font-size: 12px;
    padding: 24px 10px;
    line-height: 2;
}

.footer-brand {
    color: var(--dark-green);
    font-size: 21px;
    font-weight: 800;
}

/* HIDE STREAMLIT CHROME */

#MainMenu {
    visibility: hidden;
}

footer {
    visibility: hidden;
}

</style>
""", unsafe_allow_html=True)

# ==================================================
# HEADER
# ==================================================

header, language_col = st.columns([5, 1])

with header:
    st.markdown("""
    <div class="portal-title">
        🌾 TN Agri Schemes Portal
    </div>
    <div class="portal-subtitle">
        Government of Tamil Nadu |
        Empowering Farmers, Enriching Tamil Nadu
    </div>
    """, unsafe_allow_html=True)

with language_col:
    st.session_state.language = st.selectbox(
        "Language",
        ["English", "தமிழ்"],
        index=0 if st.session_state.language == "English" else 1
    )

st.divider()

# ==================================================
# HERO SECTION
# ==================================================

st.markdown("""
<div class="hero">
    <div class="hero-tag">🌱 TN AGRI AI ASSISTANT</div>

    <h1>Vanakkam! 👋</h1>

    <p>
        Your intelligent agricultural schemes assistant.
        <br>
        Ask anything about Tamil Nadu agriculture schemes,
        subsidies, eligibility, benefits and application procedures.
    </p>

    <p>
        <b>வணக்கம்!</b>
        தமிழ்நாடு வேளாண்மைத் திட்டங்கள் தொடர்பான
        உங்கள் கேள்விகளுக்கு இங்கே பதில் பெறுங்கள்.
    </p>
</div>
""", unsafe_allow_html=True)

# ==================================================
# QUICK ACTIONS
# ==================================================

st.markdown(
    '<div class="section-heading">🌿 Quick Actions</div>',
    unsafe_allow_html=True
)

actions = [
    ("🌱", "View Available Schemes",
     "What agriculture schemes are available for paddy farmers?"),

    ("📋", "Check Eligibility",
     "What are the eligibility criteria for paddy farmer schemes?"),

    ("📝", "Application Process",
     "How can I apply for an agriculture scheme?"),

    ("❓", "Frequently Asked Questions",
     "What are the frequently asked questions about agriculture schemes?")
]

columns = st.columns(4)

for col, (icon, title, question) in zip(columns, actions):
    with col:
        if st.button(
            f"{icon}\n\n{title}",
            key=f"action_{title}",
            use_container_width=True
        ):
            st.session_state.pending_question = question
            st.rerun()

# ==================================================
# RETRIEVAL MODE
# ==================================================

st.markdown(
    '<div class="section-heading">🔍 Select Your Search Mode</div>',
    unsafe_allow_html=True
)

mode_labels = {
    "FAISS + BM25": "traditional",
    "Neo4j Graph": "graph",
    "Combined Hybrid": "combined"
}

reverse_modes = {
    value: key for key, value in mode_labels.items()
}

selected_mode = st.radio(
    "Retrieval mode",
    list(mode_labels.keys()),
    index=list(mode_labels.values()).index(
        st.session_state.search_mode
    ),
    horizontal=True,
    label_visibility="collapsed"
)

st.session_state.search_mode = mode_labels[selected_mode]

# ==================================================
# ADVANCED SETTINGS
# ==================================================

with st.expander("⚙️ Advanced Settings"):

    st.session_state.top_k = st.slider(
        "Retrieved documents",
        min_value=1,
        max_value=10,
        value=st.session_state.top_k
    )

# ==================================================
# CHAT SECTION
# ==================================================

st.markdown(
    '<div class="section-heading">💬 Ask Your Agri Assistant</div>',
    unsafe_allow_html=True
)

# Display conversation history

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message.get("sources"):
            with st.expander("📚 View Sources"):

                for source in message["sources"]:

                    if isinstance(source, dict):

                        st.write(
                            source.get("text", source)
                        )

                        source_url = source.get("source_url")

                        if source_url:
                            st.markdown(
                                f"[Open source]({source_url})"
                            )
                    else:
                        st.write(source)

# ==================================================
# API REQUEST
# ==================================================

def get_answer(question):

    payload = {
        "question": question,
        "search_mode": st.session_state.search_mode,
        "top_k": st.session_state.top_k
    }

    try:

        response = requests.post(
            API_URL,
            json=payload,
            timeout=180
        )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.ConnectionError:
        st.error(
            "Cannot connect to the FastAPI server. "
            "Please check whether the backend is running."
        )

    except requests.exceptions.Timeout:
        st.error("The request timed out. Please try again.")

    except requests.exceptions.RequestException as error:
        st.error(f"API Error: {error}")

    return None

# ==================================================
# PROCESS USER QUERY
# ==================================================

question = st.chat_input(
    "Ask about schemes, subsidies, eligibility... / உங்கள் கேள்வியை கேளுங்கள்..."
)

if st.session_state.pending_question:
    question = st.session_state.pending_question
    st.session_state.pending_question = None

if question:

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):

        with st.spinner("🌱 Searching agricultural schemes..."):

            result = get_answer(question)

            if result:

                answer = result.get(
                    "answer",
                    "No answer was generated."
                )

                sources = result.get("sources", [])

                st.markdown(answer)

                if sources:
                    with st.expander("📚 View Sources"):
                        for source in sources:
                            st.write(source)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources
                })

# ==================================================
# SUGGESTED QUESTIONS
# ==================================================

st.markdown("**✨ Try asking:**")

suggestions = [
    "Am I eligible for a scheme?",
    "What is the subsidy amount?",
    "How do I apply?"
]

suggestion_columns = st.columns(3)

for col, suggestion in zip(suggestion_columns, suggestions):

    with col:

        if st.button(
            f"✨ {suggestion}",
            key=f"suggest_{suggestion}",
            use_container_width=True
        ):
            st.session_state.pending_question = suggestion
            st.rerun()

# ==================================================
# FOOTER
# ==================================================

st.markdown("""
<div class="footer">

    <div class="footer-brand">
        🌾 Namma Vivasayam... Namma Valarchi...
    </div>

    <p>
        This AI Assistant provides information about Tamil Nadu
        agricultural schemes.
        <br>
        For official confirmation, contact the concerned department.
    </p>

    <p>Powered by AI · Traditional RAG · Knowledge Graph RAG</p>

</div>
""", unsafe_allow_html=True)

# ==================================================
# CLEAR CONVERSATION
# ==================================================

if st.session_state.messages:

    if st.button("🗑️ Clear Conversation"):
        st.session_state.messages = []
        st.rerun()
