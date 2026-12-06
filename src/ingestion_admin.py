# Script d'ingestion des PDF admin dans Chroma (RAG)

from typing import List

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_core.documents import Document

from .config import PDFS_ADMIN_DIR, CHROMA_DIR

def load_admin_pdfs() -> List[Document]:
    print(f"[DEBUG] PDFS_ADMIN_DIR vaut : {PDFS_ADMIN_DIR}")

    all_documents: List[Document] = []

    # S'assure que le dossier existe
    PDFS_ADMIN_DIR.mkdir(parents=True, exist_ok=True)

    pdf_files = list(PDFS_ADMIN_DIR.glob("*.pdf"))
    print(f"[DEBUG] Nombre de fichiers PDF trouvés : {len(pdf_files)}")

    for pdf_path in pdf_files:
        print(f"[INFO] Chargement du PDF admin : {pdf_path}")
        loader = PyPDFLoader(str(pdf_path))
        docs = loader.load()

        # Ajoute le nom du PDF dans les métadonnées
        for d in docs:
            d.metadata = d.metadata or {}
            d.metadata["source_pdf"] = pdf_path.name

        all_documents.extend(docs)

    if not all_documents:
        print(
            "[WARN] Aucun PDF trouvé dans le dossier admin. "
            "Ajoute des fichiers dans data/pdfs_admin/ puis relance le script."
        )
    else:
        print(f"[INFO] Nombre total de pages/documents chargés : {len(all_documents)}")

    return all_documents


def split_documents(documents: List[Document]) -> List[Document]:
    if not documents:
        print("[WARN] Aucun document à découper.")
        return []

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len,
        is_separator_regex=False,
    )

    print("[INFO] Découpage des documents en chunks...")
    split_docs = text_splitter.split_documents(documents)
    print(f"[INFO] Nombre de chunks obtenus : {len(split_docs)}")

    return split_docs


def build_chroma_from_documents(documents: List[Document]) -> Chroma:
    if not documents:
        raise ValueError("Impossible de construire Chroma : aucun document fourni.")

    # S'assure que le dossier Chroma existe
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)

    print(f"[INFO] Création / mise à jour du vector store Chroma dans : {CHROMA_DIR}")

    vector_store = Chroma.from_documents(
        documents=documents,
        persist_directory=str(CHROMA_DIR),
    )

    print("[INFO] Vector store Chroma construit.")

    return vector_store


def main():
    print("=== INGESTION DES PDF ADMIN DANS CHROMA (DEBUG) ===")
    print(f"[DEBUG] CHROMA_DIR vaut : {CHROMA_DIR}")

    docs = load_admin_pdfs()
    if not docs:
        print("[STOP] Aucun document chargé, arrêt du script.")
        return

    split_docs = split_documents(docs)
    if not split_docs:
        print("[STOP] Aucun chunk disponible, arrêt du script.")
        return

    _ = build_chroma_from_documents(split_docs)

    print("=== INGESTION TERMINÉE AVEC SUCCÈS ===")


if __name__ == "__main__":
    main()