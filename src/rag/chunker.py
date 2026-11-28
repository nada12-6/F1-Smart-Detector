
from transformers import AutoTokenizer
from typing import List, Dict, Any
import sys



class TextChunker:
    def __init__(self, chunk_size=200, overlap=30):
        if not 0 < chunk_size <= 254 or not 0 <= overlap < chunk_size:
            raise ValueError("Invalid chunk size or overlap")
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.tokenizer = AutoTokenizer.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")

    # 2. Découper un texte
    def chunk_text(self, text: str) -> List[str]:
        if not text or not text.strip():
            return []

        # Tokenisation
        encoding = self.tokenizer(
            text,
            add_special_tokens=False,
            return_offsets_mapping=True,
            truncation=False
        )

        tokens = encoding["input_ids"]
        offsets = encoding["offset_mapping"]
        chunks = []
        start_idx = 0
        while start_idx < len(tokens):
            # Calculer l'indice de fin
            end_idx = min(
                start_idx + self.chunk_size, len(tokens)
            )
            # Retrouver les positions dans le texte original
            start_char = offsets[start_idx][0]
            end_char = offsets[end_idx - 1][1]

            # Extraire le texte original
            chunk_text = text[start_char:end_char]

            # Ajouter le chunk à la liste
            chunks.append(chunk_text)

            # Vérifier si la fin du texte est atteinte
            if end_idx >= len(tokens):
                break

            # Déplacer l'indice avec overlap
            start_idx = end_idx - self.overlap

        return chunks

    # 3. Découper toutes les pages
    def chunk_documents(
        self, documents: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:

        all_chunks = []

        for doc in documents:

            # Découper le texte de la page
            text_chunks = self.chunk_text(doc["text"])

            for i, chunk in enumerate(text_chunks, start=1):
                all_chunks.append({
                    "chunk_id": f"{doc['source']}#p{doc['page_number']}_text_{i}",
                    "text": chunk,
                    "source": doc["source"],
                    "page_number": doc["page_number"],
                    "season": doc["season"],
                    "version": doc["version"],
                    "publication_date": doc["publication_date"],
                    "content_type": "text"
                })

            # Traiter les tableaux Markdown
            for j, table in enumerate(doc["tables"], start=1):

                table_chunks = self.chunk_text(table)

                for i, chunk in enumerate(table_chunks, start=1):
                    all_chunks.append({
                        "chunk_id": f"{doc['source']}#p{doc['page_number']}_table_{j}_{i}",
                        "text": chunk,
                        "source": doc["source"],
                        "page_number": doc["page_number"],
                        "season": doc["season"],
                        "version": doc["version"],
                        "publication_date": doc["publication_date"],
                        "content_type": "table"
                    })

        return all_chunks
