from typing import List, Literal
from loguru import logger
from langchain.schema import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_experimental.text_splitter import SemanticChunker

from backend.core.config import settings
from backend.core.retrieval.embedder import get_embeddings

def chunk_documents(
        documents: List[Document],
        chunk_size: int = None,
        chunk_overlap: int = None,
        method: Literal["semantic", "character"] = "semantic"
) -> List[Document]:
    """
    Split documents into smaller chunks for embedding and retrieval.

    Two strategies:
    - semantic (default): splits on embedding similarity between sentences.
      Keeps semantically related content together. Better for retrieval.
    - character: splits on character count with overlap. Fallback.
    """

    chunk_size = chunk_size or settings.chunk_size
    chunk_overlap = chunk_overlap or settings.chunk_overlap

    if method == "semantic":
        try:
            splitter = SemanticChunker(
                embeddings = get_embeddings(),
                breakpoint_threshold_type = "percentile",
                breakpoint_threshold_amount = 85,
            )
            chunks = splitter.split_documents(documents)
            logger.info(
                f"Semantic chunking: {len(documents)} documents -> "
                f"{len(chunks)} chunks"
            )
        except Exception as e:
            logger.warning(
                f"Semantic chunking failed ({e}), "
                f"falling back to character splitting"
            )
            return chunk_documents(
                documents,
                chunk_size = chunk_size,
                chunk_overlap = chunk_overlap,
                method = "character",
            )
    else:
        splitter = RecursiveCharacterTextSplitter(
            chunk_size = chunk_size,
            chunk_overlap = chunk_overlap,
            separators = ["\n\n", "\n", ". ", " ", ""],
        )

        chunks = splitter.split_documents(documents)
        logger.info(
            f"Chunked {len(documents)} documents into {len(chunks)} chunks "
            f"(size = {chunk_size}, overlap = {chunk_overlap})"
        )

    # filter out empty or whitespace-only chunks
    chunks = [c for c in chunks if c.page_content.strip()]
    for chunk in chunks:
        chunk.page_content = ' '.join(chunk.page_content.split())
        
    # add chunk index to metadata so we can trace which chunk came from where
    for i, chunk in enumerate(chunks):
        chunk.metadata["chunk_index"] = i
        chunk.metadata["chunk_size"] = chunk_size
        chunk.metadata["chunk_overlap"] = chunk_overlap

    return chunks