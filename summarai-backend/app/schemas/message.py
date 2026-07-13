from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional

class MessageSchema(BaseModel):
    id: str
    session_id: str
    role: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True

class SessionCreateSchema(BaseModel):
    title: Optional[str] = "New Session"

class SessionResponseSchema(BaseModel):
    id: str
    title: str
    created_at: datetime

    class Config:
        from_attributes = True