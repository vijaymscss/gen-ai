
import streamlit as st
import requests

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="TN Agri Schemes AI Assistant",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="collapsed"
)

API_URL = "http://127.0.0.1:8000/chat"

# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "language" not in st.session_state:
    st.session_state.language = "English"

if "search_mode" not in st.session_state:
    st.session_state.search_mode = "combined"

# --------------------------------------------------
# CUSTOM CSS
# --------------------------------------------------

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: linear-gradient(180deg, #eaf7ff 0%, #f4fff0 55%, #e5f6df 100%);
}

.block-container {
    max-width: 1200px;
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}

header[data-testid="stHeader"] {
    background: transparent;
}

.hero {
    background: linear-gradient(115deg, #e8f7e9, #ffffff);
    border: 1px solid #d5ead3;
    border-radius: 28px;
    padding: 35px;
    margin: 20px 0;
    box-shadow: 0 8px 25px rgba(30, 100, 45, 0.08);
}

.hero h1 {
    color: #12632b;
    font-size: 36px;
    margin-bottom: 12px;
    font-weight: 800;
}

.hero p {
    color: #334b37;
    font-size: 17px;
    line-height: 1.7;
}

.assistant-tag {
    display: inline-block;
    background: #13852e;
    color: white;
    padding: 10px 20px;
    border-radius: 25px;
    font-weight: 600;
    margin-top: 10px;
}

.section-title {
    color: #155c2b;
    font-size: 25px;
    font-weight: 800;
    margin: 25px 0 15px 0;
}

div.stButton > button {
    background: white;
    border: 1px solid #d9eadb;
    border-radius: 18px;
    color: #175a2c;
    font-weight: 650;
    min-height: 100px;
    width: 100%;
    box-shadow: 0 4px 12px rgba(20, 90, 40, 0.06);
    transition: all 0.2s ease;
}

div.stButton > button:hover {
    border: 1px solid #13852e;
    color: #087b2a;
    background: #f0fff1;
    transform: translateY(-2px);
}

.chat-container {
    background: rgba(255,255,255,0.85);
    border: 1px solid #d9eadb;
    border-radius: 22px;
    padding: 18px;
    margin-top: 20px;
}

.disclaimer {
    text-align: center;
    color: #526354;
    font-size: 12px;
    padding: 20px 0;
}

.brand {
    color: #145d2b;
    font-size: 29px;
    font-weight: 800;
}

.brand-subtitle {
    color: #47644c;
    font-size: 13px;
}

</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# HEADER
# --------------------------------------------------

header_left, header_right = st.columns([4, 1])

with header_left:
    st.markdown("""
    <div>
        <div class="brand">🌾 TN Agri Schemes Portal</div>
        <div class="brand-subtitle">
            Government of Tamil Nadu · Empowering Farmers, Enriching Tamil Nadu
        </div>
    </div>
    """, unsafe_allow_html=True)

with header_right:
    language = st.selectbox(
        "Language",
        ["English", "தமிழ்"],
        index=0 if st.session_state.language == "English" else 1,
        label_visibility="collapsed"
    )
    st.session_state.language = language

# --------------------------------------------------
# HERO SECTION
# --------------------------------------------------

st.markdown("""
<div class="hero">
    <h1>Vanakkam! 👋</h1>
    <p>
        Welcome to your <b>TN Agri Schemes Assistant.</b><br>
        Ask me anything about Tamil Nadu agriculture schemes,
        subsidies, eligibility and application procedures.
    </p>
    <div class="assistant-tag">🌱 TN Agri AI Assistant</div>
</div>
""", unsafe_allow_html=True)

# --------------------------------------------------
# QUICK ACTIONS
# --------------------------------------------------

st.markdown(
    '<div class="section-title">🌿 Quick Actions</div>',
    unsafe_allow_html=True
)

quick_actions = st.columns(4)

action_questions = [
    ("🌱", "View Available Schemes",
     "What agriculture schemes are available for paddy farmers?"),
    ("📋", "Check Eligibility",
     "What are the eligibility criteria for agriculture schemes?"),
    ("📝", "Application Process",
     "How can I apply for an agriculture scheme?"),
    ("❓", "FAQs",
     "What are the frequently asked questions about agriculture schemes?")
]

selected_question = None

for column, (emoji, title, question) in zip(quick_actions, action_questions):
    with column:
        if st.button(f"{emoji}\n\n{title}", use_container_width=True):
            selected_question = question

# --------------------------------------------------
# RETRIEVAL SETTINGS
# --------------------------------------------------

with st.expander("⚙️ Advanced search settings"):
    mode_options = {
        "Traditional RAG (FAISS + BM25)": "traditional",
        "Knowledge Graph RAG (Neo4j)": "graph",
        "Combined Hybrid RAG": "combined"
    }

    selected_mode = st.selectbox(
        "Choose retrieval mode",
        list(mode_options.keys()),
        index=2
    )

    st.session_state.search_mode = mode_options[selected_mode]

    top_k = st.slider(
        "Number of retrieved results",
        min_value=1,
        max_value=10,
        value=5
    )

# --------------------------------------------------
# CHAT RESPONSE FUNCTION
# --------------------------------------------------

def ask_backend(question):

    payload = {
        "question": question,
        "search_mode": st.session_state.search_mode,
        "top_k": top_k
    }

    try:
        response = requests.post(
            API_URL,
            json=payload,
            timeout=120
        )

        response.raise_for_status()
        return response.json()

    except requests.exceptions.RequestException as error:
        st.error(f"Unable to connect to FastAPI: {error}")
        return None

# --------------------------------------------------
# CHAT HISTORY
# --------------------------------------------------

st.markdown(
    '<div class="section-title">💬 Ask Your Agri Assistant</div>',
    unsafe_allow_html=True
)

for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])

        if message.get("sources"):
            with st.expander("📚 View sources"):
                for source in message["sources"]:
                    if isinstance(source, dict):
                        st.write(source.get("text", source))
                        if source.get("source_url"):
                            st.markdown(
                                f"[Open source]({source['source_url']})"
                            )
                    else:
                        st.write(source)

# --------------------------------------------------
# HANDLE USER QUERY
# --------------------------------------------------

user_question = st.chat_input(
    "Type your question here... / உங்கள் கேள்வியை உள்ளிடவும்..."
)

if selected_question:
    user_question = selected_question

if user_question:

    st.session_state.messages.append({
        "role": "user",
        "content": user_question
    })

    with st.chat_message("user"):
        st.markdown(user_question)

    with st.chat_message("assistant"):

        with st.spinner("🌱 Finding relevant agriculture schemes..."):

            result = ask_backend(user_question)

            if result:

                answer = result.get(
                    "answer",
                    "Sorry, I couldn't generate an answer."
                )

                sources = result.get("sources", [])

                st.markdown(answer)

                if sources:
                    with st.expander("📚 View sources"):
                        for source in sources:
                            st.write(source)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources
                })

# --------------------------------------------------
# SUGGESTED QUESTIONS
# --------------------------------------------------

st.markdown("**✨ Try asking:**")

suggestions = st.columns(3)

suggested_questions = [
    "Am I eligible for a scheme?",
    "What is the subsidy amount?",
    "How to apply for a scheme?"
]

for column, question in zip(suggestions, suggested_questions):
    with column:
        if st.button(question, use_container_width=True):
            st.session_state.messages.append({
                "role": "user",
                "content": question
            })

            st.rerun()

# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown("""
<div class="disclaimer">
    ⓘ This AI Assistant provides information about Tamil Nadu
    Agricultural Schemes. For further assistance, contact the
    concerned department.<br><br>
    <b>🌾 Namma Vivasayam... Namma Valarchi...</b>
</div>
""", unsafe_allow_html=True)

# --------------------------------------------------
# CLEAR CHAT
# --------------------------------------------------

if st.button("🗑️ Clear Conversation"):
    st.session_state.messages = []
    st.rerun()
