from pathlib import Path

from fastapi import FastAPI
from dotenv import load_dotenv

from src.api.routes import api_router, configure_cors


PROJECT_ROOT = Path(__file__).resolve().parents[3]
BACKEND_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(BACKEND_ROOT / ".env")

app = FastAPI(title="AI Chatbot Backend", version="0.1.0")

configure_cors(app)
app.include_router(api_router)


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}
