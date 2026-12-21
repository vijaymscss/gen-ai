
import streamlit as st
import requests
import os

# --------------------------------
# Configuration
# --------------------------------

API_URL = os.getenv(
    "RAG_API_URL",
    "http://localhost:8000"
)

st.set_page_config(
    page_title="Spotify Architecture RAG",
    page_icon="🎧",
    layout="wide"
)

st.title("🎧 Spotify Architecture Assistant")
st.caption("Ask questions about the Spotify web application architecture.")

# --------------------------------
# Session State
# --------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

# --------------------------------
# Backend Health Check
# --------------------------------

try:
    response = requests.get(f"{API_URL}/health", timeout=5)
    response.raise_for_status()

    health = response.json()

    if health.get("vectorstore_loaded"):
        st.success("RAG backend connected")
    else:
        st.warning("Backend connected, but vector database is not loaded.")

except requests.RequestException:
    st.error("Unable to connect to the RAG backend.")
    st.stop()

# --------------------------------
# Display Conversation History
# --------------------------------

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message["role"] == "assistant" and message.get("sources"):
            with st.expander("View sources"):
                for source in message["sources"]:
                    filename = source.get("filename", "Unknown")
                    page = source.get("page", "Unknown")

                    st.write(f"📄 {filename} — Page {page}")

# --------------------------------
# Chat Input
# --------------------------------

if prompt := st.chat_input("Ask a question about Spotify architecture..."):

    # Display user question
    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    with st.chat_message("user"):
        st.markdown(prompt)

    # Prepare conversation history
    conversation_history = [
        {
            "role": message["role"],
            "content": message["content"]
        }
        for message in st.session_state.messages[:-1]
    ]

    # Generate assistant response
    with st.chat_message("assistant"):

        with st.spinner("Searching documents and generating answer..."):

            try:
                response = requests.post(
                    f"{API_URL}/chat",
                    json={
                        "question": prompt,
                        "conversation_history": conversation_history
                    },
                    timeout=120
                )

                response.raise_for_status()

                result = response.json()

                answer = result["answer"]
                sources = result.get("sources", [])

                st.markdown(answer)

                if sources:
                    with st.expander("View sources"):
                        for source in sources:
                            filename = source.get("filename", "Unknown")
                            page = source.get("page", "Unknown")
                            st.write(f"📄 {filename} — Page {page}")

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources
                })

            except requests.RequestException as error:

                error_message = f"Backend request failed: {error}"

                st.error(error_message)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_message,
                    "sources": []
                })
