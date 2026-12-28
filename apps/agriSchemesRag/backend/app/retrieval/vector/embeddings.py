
import logging

from langchain_huggingface import HuggingFaceEmbeddings


logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Initializes and manages the HuggingFace
    sentence-transformer embedding model.
    """

    def __init__(
        self,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        device: str | None = None,
    ):

        self.model_name = model_name

        model_kwargs = {}

        if device:
            model_kwargs["device"] = device

        logger.info(
            "Initializing embedding model: %s",
            model_name,
        )

        self.embeddings = HuggingFaceEmbeddings(
            model_name=model_name,
            model_kwargs=model_kwargs,
            encode_kwargs={
                "normalize_embeddings": True,
            },
        )

        logger.info(
            "Embedding model initialized successfully"
        )

    def get_embeddings(self):
        """
        Returns the initialized embedding object.
        """

        return self.embeddings

    def embed_query(self, query: str) -> list[float]:
        """
        Generate an embedding for a user query.
        """

        if not query or not query.strip():
            raise ValueError("Query cannot be empty")

        return self.embeddings.embed_query(query)

    def get_embedding_dimension(self) -> int:

        sample_embedding = self.embed_query(
            "TNAU agricultural schemes"
        )

        return len(sample_embedding)
