import base64
import hashlib
import re
from pathlib import Path
import edge_tts
import httpx

from app.core.config import settings


def clean_text_for_tts(text: str) -> str:
    """Strip markdown artifacts so speech sounds natural."""
    cleaned = re.sub(r"[*_`#>\[\]]", "", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:2500]


async def synthesize_hindi_speech(text_hi: str) -> tuple[str, bool, str]:
    """
    Generate or retrieve cached MP3 audio for Hindi text.
    Returns (filename, was_cached, provider_used).
    """
    clean_text = clean_text_for_tts(text_hi)
    if not clean_text:
        raise ValueError("Empty text for speech synthesis.")

    audio_dir = Path(settings.AUDIO_DIR)
    audio_dir.mkdir(parents=True, exist_ok=True)

    text_hash = hashlib.sha256(clean_text.encode("utf-8")).hexdigest()[:24]
    filename = f"{text_hash}.mp3"
    file_path = audio_dir / filename

    if file_path.exists() and file_path.stat().st_size > 0:
        return filename, True, "cache"

    # Optional Sarvam Bulbul v4 if explicitly configured
    if settings.SPEECH_PROVIDER == "sarvam" and settings.SARVAM_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    "https://api.sarvam.ai/text-to-speech",
                    headers={"api-subscription-key": settings.SARVAM_API_KEY},
                    json={
                        "inputs": [clean_text[:500]],
                        "target_language_code": "hi-IN",
                        "speaker": "anushka",
                        "model": "bulbul:v4",
                    },
                )
                if resp.status_code == 200:
                    audios = resp.json().get("audios", [])
                    if audios:
                        file_path.write_bytes(base64.b64decode(audios[0]))
                        return filename, False, "sarvam"
        except Exception:
            pass  # Fall through cleanly to free edge-tts

    # Default 100% free Edge TTS (hi-IN-SwaraNeural)
    communicate = edge_tts.Communicate(clean_text, voice="hi-IN-SwaraNeural")
    await communicate.save(str(file_path))
    return filename, False, "edge_tts"
