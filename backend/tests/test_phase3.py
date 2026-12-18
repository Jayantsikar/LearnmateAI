import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from app.speech.tts_service import clean_text_for_tts
from main import app


def test_clean_text_for_tts_strips_markdown():
    raw = "**प्रकाश संश्लेषण** (photosynthesis) #1 [पृष्ठ 96]"
    cleaned = clean_text_for_tts(raw)
    assert "*" not in cleaned
    assert "#" not in cleaned
    assert "[" not in cleaned
    assert "प्रकाश संश्लेषण" in cleaned


def test_audio_file_security_rejects_invalid_name():
    with TestClient(app) as client:
        res = client.get("/api/audio/files/not_an_mp3.txt")
        assert res.status_code == 400
