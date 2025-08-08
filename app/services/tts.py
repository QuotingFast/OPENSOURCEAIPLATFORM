import httpx
from ..config import TTS_BASE_URL
import base64
import math

async def synthesize(text: str, voice: str = "coqui") -> bytes:
    # Blocks until audio is produced; for true streaming, hit a chunked endpoint
    url = f"{TTS_BASE_URL}/api/tts"
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(url, json={"text": text, "voice": voice})
        r.raise_for_status()
        return r.content  # wav bytes

def synth_beep_ms(ms=400, freq=1000, sample_rate=8000):
    total = int(sample_rate * (ms/1000))
    pcm = []
    amp = 10000
    for n in range(total):
        val = int(amp * math.sin(2*math.pi*freq*n/sample_rate))
        pcm.append(val)
    # Reuse mu-law converter in twilio service if needed
    return pcm

