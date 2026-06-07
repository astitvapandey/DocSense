from pathlib import Path
from typing import List
from loguru import logger
from langchain.schema import Document
import pdfplumber

from backend.core.config import settings

SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".txt",
    ".md",
    ".png",
    ".jpeg",
    ".jpg",
    ".webp",
}

def extract_pdf_text_pdfplumber(file_path: Path) -> str:
    extracted_pages = []
    with pdfplumber.open(str(file_path)) as pdf:
        for page in pdf.pages:
            text = page.extract_text(
                x_tolerance = 3,
                y_tolerance = 3,
                layout = True,
            )
            if text and text.strip():
                extracted_pages.append(text)
    return "\n\n".join(extracted_pages)

def is_extraction_useful(text: str, min_chars: int = 200) -> bool:
    if not text or len(text) < min_chars:
        return False
    non_whitespace = len(text.replace(" ", "").replace("\n", ""))
    total = len(text)
    density = non_whitespace / total

    if density < 0.15:
        return False
    
    # check for many short lines with large gaps between them
    lines = [l for l in text.split("\n") if l.strip()]
    if not lines:
        return False
    
    short_lines = [l for l in lines if len(l.strip()) < 30]
    short_lines_ratio = len(short_lines) / len(lines)

    # if more than threshold of lines are very short, it is likely a design-heavy PDF with broken spatial layout
    if short_lines_ratio > 0.25:
        logger.info(
            f"High short-line ratio ({short_lines_ratio:.2f}) - "
            f"likely a design-heavy PDF, using vision"
        )
        return False
    return True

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
    logger.info(f"Loading document: {file_path.name}")

    if extension == ".pdf":
        logger.info("Attempting pdfplumber extraction...")
        text = extract_pdf_text_pdfplumber(file_path)

        if is_extraction_useful(text):
            logger.info("pdfplumber extraction successful")
            documents = [
                Document(
                    page_content = text,
                    metadata = {
                        "source": str(file_path),
                        "extraction_method" : "pdfplumber",
                    }
                )
            ]
        else:
            logger.info(
                "pdfplumber extaction poor quality - "
                "falling back to minicpm-v vision extraction"
            )
            from backend.core.ingestion.vision import extract_text_from_pdf_vision
            documents = extract_text_from_pdf_vision(file_path)
    
    elif extension in {".txt", ".md"}:
        text = file_path.read_text(encoding = "utf-8")
        documents = [Document(
            page_content = text,
            metadata = {
                "source": str(file_path),
                "extraction_method": "text",
            }
        )]

    elif extension in {".png", ".jpg", ".jpeg", ".webp"}:
        from backend.core.ingestion.vision import extract_text_from_image_file
        documents = extract_text_from_image_file(file_path)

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
                logger.error(f"Failed to load {file_path.name}: {e}")
                continue

    logger.info(
        f"Total documents loaded: {len(all_documents)} pages"
        f"from {directory}"
    )
    return all_documents