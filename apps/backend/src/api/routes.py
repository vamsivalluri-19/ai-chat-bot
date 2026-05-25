import asyncio

from fastapi import APIRouter
from fastapi.middleware.cors import CORSMiddleware

from src.models.assistant import AnswerRequest, AnswerResponse, generate_answer

api_router = APIRouter()


def configure_cors(app) -> None:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://127.0.0.1:3000"
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


@api_router.get("/api")
async def api_root() -> dict[str, str]:
    return {"message": "AI Chatbot API"}


@api_router.get("/api/auth/me")
async def read_current_user() -> dict[str, str | bool]:
    return {"id": "demo-user", "email": "demo@example.com", "authenticated": False}


@api_router.post("/api/chat", response_model=AnswerResponse)
async def create_chat_message(payload: AnswerRequest) -> AnswerResponse:
    reply = await asyncio.to_thread(generate_answer, payload.message)
    return AnswerResponse(reply=reply)


@api_router.get("/api/agents")
async def list_agents() -> dict[str, list[dict[str, str]]]:
    return {
        "agents": [
            {"id": "research", "name": "Research Agent"},
            {"id": "coding", "name": "Coding Agent"},
            {"id": "analysis", "name": "Data Analysis Agent"},
        ]
    }
