import os
from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs

load_dotenv()


def generate_voice(text: str) -> bytes:
    api_key = os.getenv("ELEVENLABS_API_KEY")
    voice_id = os.getenv("ELEVENLABS_VOICE_ID")

    if not api_key or not voice_id:
        raise RuntimeError("Voice service not configured")

    client = ElevenLabs(
        api_key=api_key,
        timeout=float(os.getenv("ELEVENLABS_TIMEOUT_SECONDS", "5"))
    )

    audio = client.text_to_speech.convert(
        voice_id=voice_id,
        model_id=os.getenv(
            "ELEVENLABS_MODEL",
            "eleven_flash_v2_5"
        ),
        text=text,
        output_format="mp3_44100_128"
    )

    audio_bytes = b"".join(audio)

    if not audio_bytes:
        raise RuntimeError("Empty audio response")

    return audio_bytes

