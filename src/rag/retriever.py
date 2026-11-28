#objectif: masquer les details techniques de mes tests
from src.rag.embedding import EmbeddingService
from src.rag.vector_store import VectorStore


class Retriever:

    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStore()

    def retrieve(self, question, top_k=6):
        query_embedding = self.embedding_service.embed_query(
            question
        )

        results = self.vector_store.search(
            query_embedding,
            top_k=top_k
        )

        return results