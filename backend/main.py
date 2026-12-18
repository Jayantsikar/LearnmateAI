from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import chapters, learning, quiz, speech, students, tutor
from app.core.config import settings
from app.models.database import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="LearnMate AI API",
    version="0.1.0",
    description="Chapter-Grounded Bilingual Tutor for First-Generation Learners",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(students.router)
app.include_router(chapters.router)
app.include_router(tutor.router)
app.include_router(quiz.router)
app.include_router(learning.router)
app.include_router(speech.router)


@app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "env": settings.APP_ENV,
        "llm_provider": settings.LLM_PROVIDER,
        "gemini_configured": bool(settings.GEMINI_API_KEY),
    }
