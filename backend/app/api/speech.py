from pathlib import Path
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.tutor import ask_tutor
from app.core.config import settings
from app.models.database import get_db
from app.schemas.phase1 import ReadingLevel
from app.schemas.phase2 import TutorAskRequest, TutorAskResponse
from app.services.llm_provider import get_llm_provider
from app.speech.tts_service import synthesize_hindi_speech

router = APIRouter(tags=["speech"])


class AudioGenerateRequest(BaseModel):
    text_hi: str = Field(..., min_length=2, max_length=3000)


class AudioGenerateResponse(BaseModel):
    audio_url: str
    cached: bool
    provider: str


class VoiceTutorResponse(BaseModel):
    transcript: str
    tutor_response: TutorAskResponse
    audio_url: str | None = None


@router.post("/api/audio/generate", response_model=AudioGenerateResponse)
async def generate_audio(payload: AudioGenerateRequest):
    try:
        filename, cached, provider = await synthesize_hindi_speech(payload.text_hi)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"TTS generation failed: {exc}")
    return AudioGenerateResponse(
        audio_url=f"/api/audio/files/{filename}",
        cached=cached,
        provider=provider,
    )


@router.get("/api/audio/files/{filename}")
async def serve_audio_file(filename: str):
    if "/" in filename or "\\" in filename or not filename.endswith(".mp3"):
        raise HTTPException(status_code=400, detail="Invalid audio filename")
    file_path = Path(settings.AUDIO_DIR) / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Audio file not found")
    return FileResponse(
        path=file_path,
        media_type="audio/mpeg",
        headers={"Cache-Control": "public, max-age=31536000"},
    )


@router.post("/api/tutor/voice", response_model=VoiceTutorResponse)
async def voice_tutor(
    audio: UploadFile = File(...),
    student_id: str = Form(...),
    chapter_id: str = Form(...),
    reading_level: ReadingLevel = Form("standard"),
    include_tts: bool = Form(True),
    db: AsyncSession = Depends(get_db),
):
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=422, detail="Empty audio recording.")
    if len(audio_bytes) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Audio exceeds 5 MB limit.")

    mime_type = audio.content_type or "audio/webm"
    llm_provider = get_llm_provider()
    transcript = await llm_provider.transcribe_audio(audio_bytes, mime_type)
    if not transcript or len(transcript.strip()) < 2:
        raise HTTPException(
            status_code=422,
            detail="आवाज़ स्पष्ट नहीं थी, कृपया दोबारा बोलें।",
        )

    tutor_res = await ask_tutor(
        TutorAskRequest(
            student_id=student_id,
            chapter_id=chapter_id,
            question=transcript,
            reading_level=reading_level,
        ),
        db=db,
    )

    audio_url: str | None = None
    if include_tts and tutor_res.answer_hi:
        try:
            filename, _, _ = await synthesize_hindi_speech(tutor_res.answer_hi)
            audio_url = f"/api/audio/files/{filename}"
        except Exception:
            audio_url = None

    return VoiceTutorResponse(
        transcript=transcript,
        tutor_response=tutor_res,
        audio_url=audio_url,
    )
