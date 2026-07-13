from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.api.v1 import health, summarize, query
from app.core.database import engine, Base
from sqlalchemy import text
from app.models.document import Document
from app.models.chunk import DocumentChunk
from app.models.message import ChatMessage

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    debug=settings.DEBUG
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows any local frontend port to connect
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
        await conn.run_sync(Base.metadata.create_all)

app.include_router(health.router, prefix=settings.API_V1_STR, tags=["System"])
app.include_router(summarize.router, prefix=settings.API_V1_STR, tags=["Documents"])
app.include_router(query.router, prefix=settings.API_V1_STR, tags=["Documents"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)