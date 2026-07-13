from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from typing import List
from app.core.database import get_db
from app.models.chunk import DocumentChunk
from app.models.message import ChatMessage, ChatSession
from app.schemas.query import QueryRequest, QueryResponse
from app.schemas.message import MessageSchema, SessionResponseSchema
from app.services.embeddings import EmbeddingService
from app.services.summarizer import SummarizerService
from langchain_core.prompts import ChatPromptTemplate

router = APIRouter()
embedding_service = EmbeddingService()
summarizer_service = SummarizerService()

# --- Endpoint 1: List all available chat sessions for sidebar ---
@router.get("/sessions", response_model=List[SessionResponseSchema])
async def get_all_sessions(db: AsyncSession = Depends(get_db)):
    stmt = select(ChatSession).order_by(ChatSession.created_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()

# --- Endpoint 2: Fetch history for a SPECIFIC session ---
@router.get("/history/{session_id}", response_model=List[MessageSchema])
async def get_session_history(session_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(ChatMessage).where(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at.asc())
    result = await db.execute(stmt)
    return result.scalars().all()

# --- Endpoint 3: Delete a specific session and its cascade messages ---
@router.delete("/session/{session_id}")
async def delete_session(session_id: str, db: AsyncSession = Depends(get_db)):
    stmt = delete(ChatSession).where(ChatSession.id == session_id)
    await db.execute(stmt)
    await db.commit()
    return {"status": "success", "message": f"Session {session_id} deleted"}

# --- Endpoint 4: Core Query & Save Loop ---
@router.post("/query", response_model=QueryResponse)
async def query_documents(
    payload: QueryRequest,
    db: AsyncSession = Depends(get_db)
):
    # 1. Handle or initialize chat session container
    current_session_id = payload.session_id

    if not current_session_id:
        trunc_title = payload.question[:25] + "..." if len(payload.question) > 25 else payload.question
        new_session = ChatSession(title=trunc_title)
        db.add(new_session)
        await db.flush()  
        current_session_id = new_session.id
    else:
        session_check = await db.get(ChatSession, current_session_id)
        if not session_check:
            raise HTTPException(status_code=404, detail="Target chat session not found")
        
        if session_check.title == "New Session" or session_check.title == "hi":
            session_check.title = payload.question[:25] + "..." if len(payload.question) > 25 else payload.question
            db.add(session_check)

    # 2. Pull Conversational History Window
    history_stmt = (
        select(ChatMessage)
        .where(ChatMessage.session_id == current_session_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(6)
    )
    history_result = await db.execute(history_stmt)
    recent_messages = list(history_result.scalars().all())[::-1]
    
    history_context = ""
    if recent_messages:
        history_context = "\n".join([f"{m.role.upper()}: {m.content}" for m in recent_messages])

    # 3. Save the user's incoming question into DB linked to session
    user_msg = ChatMessage(role="user", content=payload.question, session_id=current_session_id)
    db.add(user_msg)
    await db.commit()

    # 4. Generate Question Vector Embeddings
    try:
        question_vectors = await embedding_service.generate_embeddings([payload.question])
        question_vector = question_vectors[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to embed question: {str(e)}")

    # 5. Execute Vector Search (Filter first, then order & limit)
    stmt = select(DocumentChunk)
    if payload.document_id:
        stmt = stmt.where(DocumentChunk.document_id == payload.document_id)
    
    stmt = stmt.order_by(DocumentChunk.embedding.cosine_distance(question_vector)).limit(3)

    result = await db.execute(stmt)
    chunks = result.scalars().all()

    if not chunks:
        ai_fallback = "No relevant document context found in the database."
        ai_msg = ChatMessage(role="assistant", content=ai_fallback, session_id=current_session_id)
        db.add(ai_msg)
        await db.commit()
        return QueryResponse(answer=ai_fallback, session_id=current_session_id)

    context_text = "\n\n".join([f"--- Chunk {c.chunk_index} ---\n{c.content}" for c in chunks])

    # 6. Prompt Layout supporting natural conversation + strict RAG context
    prompt = ChatPromptTemplate.from_template(
        "You are an expert AI analysis assistant. Answer the user's question using the provided document context and chat history below.\n"
        "If the user is greeting you or asking about the immediate conversation history, reply naturally using the chat history.\n"
        "If they are asking a question that requires document context, rely strictly on the provided document context.\n"
        "If the answer cannot be found in the provided document context, politely explain that you cannot find this information in the uploaded document and offer to help them query other parts of the document instead.\n\n"
        "--- CHAT HISTORY MEMORY ---\n"
        "{chat_history}\n\n"
        "--- DOCUMENT CONTEXT ---\n"
        "{context}\n\n"
        "Current Question: {question}\n\n"
        "Answer:"
    )
    
    try:
        chain = prompt | summarizer_service.llm
        response = await chain.ainvoke({
            "chat_history": history_context if history_context else "No prior history.",
            "context": context_text, 
            "question": payload.question
        })
        
        # 7. Persist AI Response
        ai_msg = ChatMessage(role="assistant", content=response.content, session_id=current_session_id)
        db.add(ai_msg)
        await db.commit()

        return QueryResponse(answer=response.content, session_id=current_session_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI synthesis failed: {str(e)}")