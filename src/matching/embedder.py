from src.config import Settings
from src.core.ports import Embedder


class LocalEmbedder(Embedder):
    """Embedder adapter using a local sentence-transformers model (GPU if available)."""

    def __init__(self, model_name: str, dim: int, max_seq_length: int = 384) -> None:
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name)
        # Default max_seq_length (128 tokens) truncates job descriptions down to
        # little more than the company's boilerplate intro, making unrelated
        # postings from the same company embed as near-duplicates. Raise it so
        # the role-specific content actually reaches the encoder.
        self._model.max_seq_length = max_seq_length
        self._dim = dim

    @property
    def dimension(self) -> int:
        return self._dim

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = self._model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return vectors.tolist()


_embedder_instance: Embedder | None = None


def get_embedder(settings: Settings) -> Embedder:
    global _embedder_instance
    if _embedder_instance is not None:
        return _embedder_instance
    if settings.embedding_provider == "local":
        _embedder_instance = LocalEmbedder(
            model_name=settings.embedding_model, dim=settings.embedding_dim
        )
        return _embedder_instance
    raise ValueError(f"Embedding provider not implemented: {settings.embedding_provider}")
