from time import perf_counter
from app.services.audio_cache import APPROVED_CUES, get_audio_url

for cue in sorted(APPROVED_CUES):
    start = perf_counter()
    url = get_audio_url(cue)
    elapsed = (perf_counter() - start) * 1000

    print({
        "cue": cue,
        "status": "READY" if url else "FALLBACK",
        "audio_url": url,
        "latency_ms": round(elapsed, 2)
    })
