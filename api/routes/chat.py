from fastapi import APIRouter
from api.schema import ChatRequest, ChatResponse
from src.rag.rag_pipeline import RAGPipeline

router = APIRouter()

rag = RAGPipeline()

@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    answer = rag.ask(request.question)
    return ChatResponse(answer=answer)