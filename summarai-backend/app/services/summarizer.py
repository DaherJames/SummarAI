from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from app.core.config import get_settings

class SummarizerService:
    def __init__(self):
        settings = get_settings()
        # Initialize the ChatOpenAI client
        self.llm = ChatOpenAI(
            model="gpt-4o-mini", 
            temperature=0.2, 
            openai_api_key=settings.OPENAI_API_KEY
        )
        
    async def generate_summary(self, text: str) -> str:
        prompt = ChatPromptTemplate.from_template(
            "Write a concise but comprehensive professional summary of the following document. "
            "Highlight key decisions, metrics, and actionable items:\n\n{text}"
        )
        chain = prompt | self.llm
        response = await chain.ainvoke({"text": text})
        return response.content