import logging
import os
from typing import Optional

from dotenv import load_dotenv
from langchain_core.language_models.chat_models import BaseChatModel



load_dotenv()
logger = logging.getLogger(__name__)



def get_llm(temperature: float = 0.2) -> Optional[BaseChatModel]:
    """
    Initialize a LangChain chat LLM from environment variables.
    Supports OpenAI API key.
    """

    openai_key = os.getenv("OPENAI_API_KEY") or os.getenv("OPENAPIKEY")

    if openai_key:
        from langchain_openai import ChatOpenAI

        model_name = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

        logger.info("Using OpenAI LLM: %s", model_name)

        return ChatOpenAI(
            model=model_name,
            temperature=temperature,
            api_key=openai_key
        )

    return None



# def invokeAPI(context_: str, query_: str, model: str = "gpt-4o-mini") -> str:
#     """Invoke OpenAI chat completions directly using OPENAPIKEY from .env."""
#     api_key = os.getenv("OPENAPIKEY")
#     if not api_key:
#         raise RuntimeError("OPENAPIKEY not found in .env or environment")

#     logger.info("Invoking LLM (%s)...", model)
#     prompt = f"Use ONLY this text:\n\n{context_}\n\nFor the query: {query_}"

#     client = wrap_openai(OpenAI(api_key=api_key))
#     response = client.chat.completions.create(
#         model=model,
#         messages=[{"role": "user", "content": prompt}],
#     )
#     answer = response.choices[0].message.content or ""
#     logger.info("Generated response successfully.")
#     return answer
