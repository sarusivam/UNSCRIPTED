import hashlib
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from app.services.voice_service import generate_voice

CACHE_DIR = Path(__file__).resolve().parents[2] / "audio_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

APPROVED_CUES = {
    "Tracking unavailable. Check camera framing.",
    "Session completed.",
    "Repetition recorded.",
    "Movement feedback is available.",
    "Model feedback is currently unavailable."
}


def get_audio_url(text: str) -> str | None:
    if text not in APPROVED_CUES:
        return None

    identity = "|".join([
        os.getenv("ELEVENLABS_VOICE_ID", ""),
        os.getenv("ELEVENLABS_MODEL", "eleven_flash_v2_5"),
        text
    ])

    key = hashlib.sha256(
        identity.encode("utf-8")
    ).hexdigest()

    path = CACHE_DIR / f"{key}.mp3"

    if path.exists() and path.stat().st_size > 0:
        return f"/audio/{key}.mp3"

    temporary_path = None

    try:
        audio = generate_voice(text)

        with NamedTemporaryFile(
            dir=CACHE_DIR,
            delete=False
        ) as file:
            temporary_path = Path(file.name)
            file.write(audio)

        temporary_path.replace(path)

        return f"/audio/{key}.mp3"

    except Exception:
        return None

    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()
