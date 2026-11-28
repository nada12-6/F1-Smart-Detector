import pdfplumber
from typing import List, Dict, Any

# j considéré une strcuture de liste de dictionnaires, où chaque dictionnaire représente une page du PDF

import pdfplumber
from typing import List, Dict, Any
from pathlib import Path


def load_document(pdf_path: str) -> List[Dict[str, Any]]:

    with pdfplumber.open(pdf_path) as pdf:

        documents = [{
                "page_number": i + 1,
                "source": Path(pdf_path).name,
                "text": page.extract_text() or "",
                "tables": page.extract_tables()}
            for i, page in enumerate(pdf.pages)]

    return documents