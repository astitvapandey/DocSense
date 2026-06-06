from pathlib import Path
from typing import List
from loguru import logger
from langchain.schema import Document
from langchain_community.document_loaders import PyPDFLoader, TextLoader

from backend.core.config import settings

SUPPORTED_EXTENSIONS = {
    ".pdf": PyPDFLoader,
    ".txt": TextLoader,
    ".md": TextLoader,
}

def load_document(file_path: Path) -> List[Document]:
    """
    Load a single document from disk into LangChain Document objects.
    Each Document has two parts:
    - page_context: the raw text
    - metadata: dict with source, page number, etc.
    """
    extension = file_path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type: {extension}. "
            f"Supported types: {list(SUPPORTED_EXTENSIONS.keys())}"
        )
    
    loader_class = SUPPORTED_EXTENSIONS[extension]
    loader = loader_class(str(file_path))

    logger.info(f"Loading document: {file_path.name}")
    documents = loader.load()

    # add filename to metadata on every page/chunk
    for doc in documents:
        doc.metadata["filename"] = file_path.name
        doc.metadata["file_path"] = str(file_path)

    logger.info(f"Loaded {len(documents)} pages from {file_path.name}")
    return documents

def load_all_documents(directory: Path = None) -> List[Document]:
    """
    Load all supported documents from the documents directory.
    """

    if directory is None:
        directory = settings.documents_dir

    if not directory.exists():
        logger.warning(f"Documents directory does not exist: {directory}")
        return []
    
    all_documents = []

    for file_path in directory.iterdir():
        if file_path.suffix.lower() in SUPPORTED_EXTENSIONS:
            try:
                docs = load_document(file_path)
                all_documents.extend(docs)
            except Exception as e:
                logger.error(f"Filed to load {file_path.name}: {e}")
                continue

    logger.info(
        f"Total documents loaded: {len(all_documents)} pages"
        f"from {directory}"
    )
    return all_documents

