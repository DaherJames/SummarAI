from pydantic import BaseModel
from typing import Optional

class QueryRequest(BaseModel):
    question: str
    document_id: Optional[str] = None
    session_id: Optional[str] = None

class QueryResponse(BaseModel):
    answer: str
    session_id: str