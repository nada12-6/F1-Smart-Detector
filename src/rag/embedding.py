import logging
from typing import List, Dict, Any
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)


class EmbeddingService:
    def __init__(self):
        self.model = SentenceTransformer("all-MiniLM-L6-v2")
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        try:
            embeddings = self.model.encode(
                texts,
                normalize_embeddings=True
            )

            logger.info(
                f"Generated embeddings for {len(texts)} texts"
            )

            return embeddings.tolist()

        except Exception as e:
            logger.error(f"Embedding failed: {e}")
            raise

    def embed_query(self, query: str) -> List[float]: return self.embed_texts([query])[0]

    def embed_chunks(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        texts = [chunk["text"] for chunk in chunks]
        embeddings = self.embed_texts(texts)
        return [
            {
                **chunk,
                "embedding": vector
            }
            for chunk, vector in zip(chunks, embeddings)
        ]