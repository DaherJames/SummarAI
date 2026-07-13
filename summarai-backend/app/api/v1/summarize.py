from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.models.document import Document
from app.models.chunk import DocumentChunk
from app.schemas.document import DocumentResponse
from app.services.summarizer import SummarizerService
from app.services.embeddings import EmbeddingService  # Added

router = APIRouter()
summarizer_service = SummarizerService()
embedding_service = EmbeddingService()  # Added

@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    if not file.filename.endswith('.txt'):
        raise HTTPException(status_code=400, detail="Only .txt files are supported for now.")
    
    try:
        contents = await file.read()
        text_content = contents.decode("utf-8")
    except Exception:
        raise HTTPException(status_code=400, detail="Could not decode file content.")

    # 1. Generate live AI summary
    try:
        ai_summary = await summarizer_service.generate_summary(text_content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Summarization failed: {str(e)}")

    # 2. Save parent document metadata
    db_document = Document(
        filename=file.filename,
        content=text_content,
        summary=ai_summary
    )
    db.add(db_document)
    await db.flush()  # Flushes to get db_document.id before final commit

    # 3. Chunk text and generate vector embeddings
    try:
        chunks = embedding_service.split_text(text_content)
        if chunks:
            vectors = await embedding_service.generate_embeddings(chunks)
            
            # Create chunk instances
            for i, (chunk_text, vector) in enumerate(zip(chunks, vectors)):
                db_chunk = DocumentChunk(
                    document_id=db_document.id,
                    content=chunk_text,
                    chunk_index=i,
                    embedding=vector
                )
                db.add(db_chunk)
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to generate vector embeddings: {str(e)}")

    await db.commit()
    await db.refresh(db_document)

    return db_document