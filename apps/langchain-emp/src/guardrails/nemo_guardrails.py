import logging
import os
from pathlib import Path
from typing import Optional

from nemoguardrails import LLMRails, RailsConfig
from nemoguardrails.integrations.langchain.runnable_rails import RunnableRails

logger = logging.getLogger(__name__)


def get_guardrails_config_path() -> Path:
    """Return the path to the NeMo Guardrails configuration directory."""
    return Path(__file__).resolve().parents[1] / "config" / "guardrails"


def load_runnable_rails(
    config_dir: Optional[Path] = None,
) -> Optional[RunnableRails]:
    """
    Load NeMo Guardrails from config.yml / rails.co and return a RunnableRails wrapper.
    Returns None if no OpenAI API key is configured.
    """
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("OPENAPIKEY")
    if not api_key:
        logger.warning("No OpenAI API key found; skipping NeMo Guardrails initialization.")
        return None

    # NeMo Guardrails expects OPENAI_API_KEY in the environment
    if not os.getenv("OPENAI_API_KEY"):
        os.environ["OPENAI_API_KEY"] = api_key

    resolved_dir = config_dir or get_guardrails_config_path()
    if not resolved_dir.exists():
        logger.warning("Guardrails config directory not found: %s", resolved_dir)
        return None

    config = RailsConfig.from_path(str(resolved_dir))
    logger.info("Loaded NeMo Guardrails from %s", resolved_dir)
    return RunnableRails(config=config)
