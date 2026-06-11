import shutil
import tempfile
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from loguru import logger

from backend.core.ingestion.pipeline import ingest_file
from backend.api.models.schemas import IngestResponse

router = APIRouter()

@router.post("/ingest/file", response_model = IngestResponse)
async def ingest_document(file: UploadFile = File(...), session_id: str = Form(default = None)):
    """
    Upload and ingest a document into the vector store.
    Accepts PDF, TXT, and MD files.
    """
    allowed_extensions = {".pdf", ".txt", ".md"}
    file_extension = Path(file.filename).suffix.lower()

    if file_extension not in allowed_extensions:
        raise HTTPException(
            status_code = 400,
            detail = f"Unsupported file type: {file_extension}. "
                     f"AllowedL {allowed_extensions}"
        )
    
    # save uploaded file to a temp location
    # we can't process a file stream directly - we need it on disk
    with tempfile.NamedTemporaryFile(
        delete = False,
        suffix = file_extension
    ) as tmp_file:
        shutil.copyfileobj(file.file, tmp_file)
        tmp_path = Path(tmp_file.name)
        final_path = tmp_path.parent / file.filename
        tmp_path.rename(final_path)
        tmp_path = final_path

    try:
        logger.info(f"Ingesting uploaded file: {file.filename}")
        result = ingest_file(tmp_path, session_id = session_id)

        # override filename in result with original name
        result["filename"] = file.filename
        return IngestResponse(**result)
    
    except Exception as e:
        logger.error(f"Ingestion failed for {file.filename}: {e}")
        raise HTTPException(
            status_code = 500,
            detail = f"Ingestion failed: {str(e)}"
        )
    finally:
        # always clean up temp file
        tmp_path.unlink(missing_ok = True)
