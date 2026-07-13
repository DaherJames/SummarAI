from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class DocumentResponse(BaseModel):
    id: str
    filename: str
    content: str
    summary: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True