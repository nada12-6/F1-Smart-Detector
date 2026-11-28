from supabase import create_client, Client
from src.config import settings


class VectorStore:
    def __init__(self):
        self.client: Client = create_client(
            settings.supabase_url,
            settings.supabase_key
        )
        self.table_name = "document_chunks"

    def upsert_chunks(self, chunks):
        if not chunks:
            return

        self.client.table(self.table_name).upsert(
            chunks,
            on_conflict="chunk_id"
        ).execute()
    def search(self, query_embedding, top_k=6,
               min_similarity=0.0):

        response = self.client.rpc(
            "match_chunks",
            {
                "query_embedding": query_embedding,
                "match_count": top_k,
                "min_similarity": min_similarity
            }
        ).execute()

        return response.data