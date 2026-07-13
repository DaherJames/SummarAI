from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from app.core.config import get_settings

class EmbeddingService:
    def __init__(self):
        settings = get_settings()
        self.embeddings_model = OpenAIEmbeddings(
            model="text-embedding-3-small",
            openai_api_key=settings.OPENAI_API_KEY
        )
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len
        )

    def split_text(self, text: str) -> list[str]:
        return self.text_splitter.split_text(text)

    async def generate_embeddings(self, texts: list[str]) -> list[list[float]]:
        # Generates vector arrays for all chunks asynchronously
        return await self.embeddings_model.aembed_documents(texts)