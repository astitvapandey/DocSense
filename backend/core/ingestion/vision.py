import base64
import httpx
from pathlib import Path
from typing import List
from loguru import logger
from langchain.schema import Document
from pdf2image import convert_from_path

from backend.core.config import settings

def image_to_base64(image_path: Path) -> str:
    """
    Convert an image file to base64 string.
    Ollama's vision API expects images as base64-encoded strings.
    """
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")
    
def pil_image_to_base64(pil_image) -> str:
    """
    Convert a PIL Image Object (from pdf2image) to base64 string.
    """
    import io
    buffer = io.BytesIO()
    pil_image.save(buffer, format = "PNG")
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("utf-8")

def extract_text_from_image_b64(
        image_b64: str,
        prompt: str = None,
) -> str:
    """
    Send an image to minicpm-v via Ollama and extract text from it.
    minicpm-v is a vision-language model -- it reads images and responds to natural language prompts about them.
    """
    if prompt is None:
        prompt = """You are an OCR system. Your ONLY job is to transcribe text from this image.
        
RULES:
1. Output ONLY the text you see in the image, nothing else.
2. Do NOT describe the image.
3. Do NOT add commentary or explanation.
4. Do NOT use markdown formatting or code blocks.
5. Preserve the spatial layout -- if text appears side by side, put it on the same line.
6. If you see a name, just write the name.
7. Start transcribing immediately with no preamble

Transcribe all text now:"""

    payload = {
        "model": "minicpm-v",
        "prompt": prompt,
        "images": [image_b64],
        "stream": False,
    }

    logger.info("Sending image to minicpm-v for text extraction...")

    try:
        response = httpx.post(
            f"{settings.ollama_base_url}/api/generate",
            json = payload,
            timeout = 120.0, # vision inference takes longer than text
        )
        response.raise_for_status()
        extracted = response.json().get("response", "")
        logger.info(f"Extracted {len(extracted)} characters from image")
        return extracted
    
    except httpx.TimeoutException:
        logger.error("minicpm-v timed out -- image may be too complex")
        return ""
    except Exception as e:
        logger.error(f"Vision extraction failed: {e}")
        return ""

def extract_text_from_pdf_vision(file_path: Path) -> List[Document]:
    """
    Convert each PDF page into an image, then extract text via minicpm-v.
    This handles design-heavy PDFs where text extraction fails.
    """
    logger.info(f"Converting PDF to images: {file_path.name}")

    # convert all pages to PIL image at 200 DPI
    # higher DPI = better quality = better extraction, but slower
    pil_pages = convert_from_path(
        str(file_path),
        dpi = 200,
        fmt = "PNG",
    )

    logger.info(f"Converted {len(pil_pages)} pages -- extracting text via minicpm-v")

    documents = []
    for i, pil_image in enumerate(pil_pages):
        logger.info(f"Processing page {i + 1}/{len(pil_pages)}")

        image_b64 = pil_image_to_base64(pil_image)
        text = extract_text_from_image_b64(image_b64)

        if text.strip():
            documents.append(Document(
                page_content = text,
                metadata = {
                    "source": str(file_path),
                    "filename": file_path.name,
                    "file_path": str(file_path),
                    "page": i + 1,
                    "extraction_method": "vision",
                }
            ))

    logger.info(
        f"Vision extraction complete: {len(documents)} pages "
        f"extracted from {file_path.name}"
    )
    return documents

def extract_text_from_image_file(file_path: Path) -> List[Document]:
    """
    Extract text from a standalone image file (PNG, JPG, WEBP).
    """
    logger.info(f"Extracting text from image: {file_path.name}")

    image_b64 = image_to_base64(file_path)
    text = extract_text_from_image_b64(image_b64)

    if not text.strip():
        logger.warning(f"No text extracted from image: {file_path.name}")
        return []
    
    return [Document(
        page_content = text,
        metadata = {
            "source": str(file_path),
            "filename": file_path.name,
            "file_path": str(file_path),
            "page": 1,
            "extraction_method": "vision",
        }
    )]