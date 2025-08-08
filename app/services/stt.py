import asyncio
import json
import websockets
from ..config import STT_WS_URL

async def stream_mulaw_to_text(mulaw_b64_iter):
    async with websockets.connect(STT_WS_URL) as ws:
        # Vosk expects raw PCM16; we'd convert mu-law to PCM here in a real impl
        # For demo, we just send an empty frame to trigger readiness and then close
        await ws.send(json.dumps({"config": {"sample_rate": 8000}}))
        async for _ in mulaw_b64_iter:
            # TODO: decode mu-law to PCM16 and send via ws.send(binary)
            pass
        await ws.close()
    return ""

