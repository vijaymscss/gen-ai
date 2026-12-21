import sys
from pathlib import Path

# Add project root to Python path
PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from rag.main import TamilNaduSchemesRAG


st.set_page_config(
    page_title="Tamil Nadu Schemes AI",
    page_icon="🏛️",
    layout="wide"
)


@st.cache_resource
def load_rag():
    return TamilNaduSchemesRAG()


rag = load_rag()


st.title("🏛️ Tamil Nadu Government Schemes AI")
st.caption(
    "Ask questions about Tamil Nadu government schemes "
    "using AI-powered Knowledge Graph RAG."
)


if "messages" not in st.session_state:
    st.session_state.messages = []


with st.sidebar:
    st.header("Tamil Nadu Schemes")
    st.write(
        "Explore government schemes, eligibility, "
        "benefits and application details."
    )

    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()


# Display previous messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# User input
question = st.chat_input("Ask about Tamil Nadu government schemes...")


if question:
    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Searching government schemes..."):
            try:
                result = rag.ask_question(question)

                answer = result["answer"]

                st.markdown(answer)

                if result.get("sources"):
                    st.markdown("### Sources")

                    for source in result["sources"]:
                        st.markdown(f"- [{source}]({source})")

                if result.get("retrieved_schemes"):
                    with st.expander("Retrieved schemes"):
                        for scheme in result["retrieved_schemes"]:
                            st.write(scheme)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer
                })

            except Exception as error:
                st.error(f"Something went wrong: {error}")
