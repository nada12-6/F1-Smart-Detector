import re 
# permet de manipuler du texte à l'aide des expressions régulières (Regular Expressions ou Regex) et srtt automatiser le nettoyage

from typing import List, Dict, Any
def clean_text(text: str) -> str:
    # Supprimer le copyright répétitif
    text = re.sub(
        r"©\s*2026\s*Fédération Internationale de l[’']Automobile",
        "",
        text)
    # Supprimer le titre répétitif du pied de page
    text = re.sub(r"2026\s+Form\s*ula\s+1:\s*Sporting Regulations","",
        text)
    # Supprimer la date du pied de page
    text = re.sub(r"28 April 2026", "", text)
    # Supprimer le numéro de version
    text = re.sub(r"Issue\s+06", "", text)
    # Normaliser les espaces multiples
    text = re.sub(r"[ \t]+", " ", text)
    # Supprimer les sauts de ligne excessifs
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Supprimer le résidu au début de la page
    text = re.sub(r"\A\s*B\s*\n\s*0\s*\n", "", text)
    # Supprimer le résidu à la fin de la page
    text = re.sub(r"\n\s*B\s+\d+\s*\Z", "", text)
    return text.strip()


#Transformer un tableau représenté par une liste  en une char structurée, afin que notre modèle d'embedding puisse l'exploiter

def table_to_markdown(table: List[List[Any]]) -> str:
    if not table:
        return ""
    rows = []
    # Nettoyer les cellules
    for row in table:
        cleaned_row = [
            #Method Chaining
            str(cell).replace("\n", " ").replace("|", r"\|").strip()
            if cell is not None else ""
            for cell in row ]
        rows.append(cleaned_row)
    # Uniformiser le nombre de colonnes
    num_columns = max(len(row) for row in rows)
    if num_columns == 0:
        return ""
    rows = [row + [""] * (num_columns - len(row))for row in rows ]
    # Construire le Markdown
    markdown = []
    # En-tête du tableau
    markdown.append("| " + " | ".join(rows[0]) + " |")
    # Séparateur Markdown
    markdown.append("| " + " | ".join(["---"] * num_columns) + " |")
    # Lignes restantes
    for row in rows[1:]:
        markdown.append("| " + " | ".join(row) + " |")
    return "\n".join(markdown)

def preprocess_documents(documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    cleaned_documents = [
        {**doc,
        "text": clean_text(doc["text"]),
        "tables": [
            table_to_markdown(table)
            for table in doc["tables"]
             if table],
            "season": 2026,
            "version": "Issue 06",
            "publication_date": "2026-04-28"
        }
        for doc in documents]
    return cleaned_documents