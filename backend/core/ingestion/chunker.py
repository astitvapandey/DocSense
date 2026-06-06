from typing import List
from loguru import logger
from langchain.schema import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter

from backend.core.config import settings

def chunk_documents(
        documents: List[Document],
        chunk_size: int = None,
        chunk_overlap: int = None,
) -> List[Document]:
    """
    Split documents into smaller chunks for embedding and retrieval.

    RecursiveCharacterTextSplitter tries to split on paragraphs first, then sentences, then words, then characters -- in that order.
    This keeps semantically related text together as much as possible.
    """

    chunk_size = chunk_size or settings.chunk_size
    chunk_overlap = chunk_overlap or settings.chunk_overlap

    splitter = RecursiveCharacterTextSplitter(
        chunk_size = chunk_size,
        chunk_overlap = chunk_overlap,
        separators = ["\n\n", "\n", ". ", " ", ""],
    )

    chunks = splitter.split_documents(documents)

    # add chunk index to metadata so we can trace which chunk came from where
    for i, chunk in enumerate(chunks):
        chunk.metadata["chunk_index"] = i
        chunk.metadata["chunk_size"] = chunk_size
        chunk.metadata["chunk_overlap"] = chunk_overlap

    logger.info(
        f"Chunked {len(documents)} documents into {len(chunks)} chunks "
        f"(size = {chunk_size}, overlap = {chunk_overlap})"
    )

    return chunks