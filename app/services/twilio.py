from fastapi import APIRouter, Request, HTTPException, WebSocket
from fastapi.responses import PlainTextResponse
from ..config import PUBLIC_BASE_URL, TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER, STT_WS_URL
from .. import schemas
from . import tts as tts_service
import httpx
import json
import base64
import math
import asyncio
import websockets
import audioop
import wave
import io
import logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

router = APIRouter()

@router.post("/twilio/voice")
async def voice_webhook(request: Request):
    # Derive the stream URL from the inbound request to ensure host/proto match what Twilio used
    proto = request.headers.get("x-forwarded-proto", request.url.scheme)
    host = request.headers.get("x-forwarded-host", request.headers.get("host"))
    ws_scheme = "wss" if proto == "https" else "ws"
    stream_url = f"{ws_scheme}://{host}/twilio/media"
    logger.debug(f"Twilio voice_webhook stream_url={stream_url}")

    twiml = f"""
    <Response>
      <Connect>
        <Stream url="{stream_url}" />
      </Connect>
    </Response>
    """.strip()
    return PlainTextResponse(twiml, media_type="text/xml")

@router.post("/twilio/configure")
async def twilio_configure(req: schemas.TwilioConfigureIn):
    if not (TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN):
        raise HTTPException(status_code=400, detail="Twilio credentials not set on server")
    base = f"https://api.twilio.com/2010-04-01/Accounts/{TWILIO_ACCOUNT_SID}"
    auth = (TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    voice_url = f"{PUBLIC_BASE_URL}/twilio/voice"

    async with httpx.AsyncClient(timeout=30, auth=auth) as client:
        # Find incoming phone number SID by E.164
        resp = await client.get(f"{base}/IncomingPhoneNumbers.json", params={"PhoneNumber": req.phone})
        if resp.status_code != 200:
            raise HTTPException(status_code=502, detail=f"Twilio search failed: {resp.text}")
        data = resp.json()
        items = data.get("incoming_phone_numbers", [])
        if not items:
            raise HTTPException(status_code=404, detail="Phone number not found in Twilio account")
        pn_sid = items[0]["sid"]
        # Update webhook
        upd = await client.post(f"{base}/IncomingPhoneNumbers/{pn_sid}.json", data={
            "VoiceUrl": voice_url,
            "VoiceMethod": "POST"
        })
        if upd.status_code not in (200, 201):
            raise HTTPException(status_code=502, detail=f"Twilio update failed: {upd.text}")
        return {"ok": True, "voice_url": voice_url, "phone_sid": pn_sid}

@router.post("/twilio/outbound")
async def twilio_outbound(req: schemas.TwilioConfigureIn):
    if not (TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_FROM_NUMBER):
        raise HTTPException(status_code=400, detail="Twilio credentials or from number not set on server")
    base = f"https://api.twilio.com/2010-04-01/Accounts/{TWILIO_ACCOUNT_SID}"
    auth = (TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    stream_url = PUBLIC_BASE_URL.replace("http://", "ws://").replace("https://", "wss://") + "/twilio/media"
    twiml = f"""
    <Response>
      <Connect>
        <Stream url="{stream_url}" />
      </Connect>
    </Response>
    """.strip()
    data = {
        "To": req.phone,
        "From": TWILIO_FROM_NUMBER,
        "Url": f"{PUBLIC_BASE_URL}/twilio/voice",
        "Method": "POST"
    }
    async with httpx.AsyncClient(timeout=30, auth=auth) as client:
        resp = await client.post(f"{base}/Calls.json", data=data)
        if resp.status_code not in (200, 201):
            raise HTTPException(status_code=502, detail=f"Twilio outbound failed: {resp.text}")
        return resp.json()

@router.post("/twilio/test")
async def twilio_test(req: schemas.TwilioConfigureIn):
    if not (TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_FROM_NUMBER):
        raise HTTPException(status_code=400, detail="Twilio credentials or from number not set on server")
    base = f"https://api.twilio.com/2010-04-01/Accounts/{TWILIO_ACCOUNT_SID}"
    auth = (TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    test_url = f"{PUBLIC_BASE_URL}/twilio/voice"
    data = {
        "To": req.phone,
        "From": TWILIO_FROM_NUMBER,
        "Url": test_url,
        "Method": "POST"
    }
    async with httpx.AsyncClient(timeout=30, auth=auth) as client:
        resp = await client.post(f"{base}/Calls.json", data=data)
        if resp.status_code not in (200, 201):
            raise HTTPException(status_code=502, detail=f"Twilio test call failed: {resp.text}")
        return resp.json()

@router.post("/twilio/gather")
async def twilio_gather(request: Request):
    form = await request.form()
    speech = (form.get("SpeechResult") or "").strip()
    if not speech:
        twiml = f"""
        <Response>
          <Say voice="alice">I did not hear anything. Let's try again.</Say>
          <Gather input="speech" action="{PUBLIC_BASE_URL}/twilio/gather" method="POST" speechTimeout="auto">
            <Say voice="alice">Say something now.</Say>
          </Gather>
          <Say voice="alice">No input detected. Goodbye.</Say>
        </Response>
        """.strip()
        return PlainTextResponse(twiml, media_type="application/xml")

    twiml = f"""
    <Response>
      <Say voice="alice">You said: {speech}.</Say>
      <Pause length="1"/>
      <Say voice="alice">Thanks for testing. Goodbye.</Say>
    </Response>
    """.strip()
    return PlainTextResponse(twiml, media_type="application/xml")

# --- Media Streams (WSS) ---

def _wav_bytes_to_mulaw_chunks(wav_bytes: bytes, target_rate: int = 8000, chunk_ms: int = 20):
    buf = io.BytesIO(wav_bytes)
    with wave.open(buf, 'rb') as w:
        n_channels = w.getnchannels()
        sampwidth = w.getsampwidth()
        framerate = w.getframerate()
        n_frames = w.getnframes()
        pcm = w.readframes(n_frames)
    if n_channels != 1:
        pcm = audioop.tomono(pcm, sampwidth, 1, 1)
    if sampwidth != 2:
        pcm = audioop.lin2lin(pcm, sampwidth, 2)
    if framerate != target_rate:
        pcm, _ = audioop.ratecv(pcm, 2, 1, framerate, target_rate, None)
    samples_per_chunk = int(target_rate * (chunk_ms/1000.0))
    bytes_per_chunk = samples_per_chunk * 2
    for i in range(0, len(pcm), bytes_per_chunk):
        chunk = pcm[i:i+bytes_per_chunk]
        if not chunk:
            break
        ulaw = audioop.lin2ulaw(chunk, 2)
        yield base64.b64encode(ulaw).decode()

def _pcm16_to_mulaw(pcm_samples):
    MULAW_MAX = 0x1FFF
    BIAS = 0x84
    result = bytearray()
    for s in pcm_samples:
        sign = (s >> 8) & 0x80
        if sign != 0:
            s = -s
        if s > MULAW_MAX:
            s = MULAW_MAX
        s = s + BIAS
        exponent = 7
        mask = 0x4000
        while (s & mask) == 0 and exponent > 0:
            mask >>= 1
            exponent -= 1
        mantissa = (s >> (exponent + 3)) & 0x0F
        mulaw = ~(sign | (exponent << 4) | mantissa) & 0xFF
        result.append(mulaw)
    return bytes(result)

def _generate_beep_mulaw(ms=300, freq=1000, sample_rate=8000):
    total = int(sample_rate * (ms/1000))
    pcm = bytearray()
    amplitude = 10000
    for n in range(total):
        val = int(amplitude * math.sin(2*math.pi*freq*n/sample_rate))
        pcm.extend(val.to_bytes(2, 'little', signed=True))
    ulaw = audioop.lin2ulaw(bytes(pcm), 2)
    return base64.b64encode(ulaw).decode()

async def _send_tts(ws: WebSocket, stream_sid: str, text: str):
    try:
        wav = await tts_service.synthesize(text)
        frame_count = 0
        for payload in _wav_bytes_to_mulaw_chunks(wav, 8000, 20):
            await ws.send_text(json.dumps({
                "event": "media",
                "streamSid": stream_sid,
                "media": {
                    "payload": payload,
                    "contentType": "audio/x-mulaw;rate=8000",
                    "track": "outbound"
                }
            }))
            frame_count += 1
            if frame_count % 10 == 0:
                await ws.send_text(json.dumps({
                    "event": "mark",
                    "streamSid": stream_sid,
                    "mark": {"name": f"m{frame_count}"}
                }))
            await asyncio.sleep(0.02)
        # small trailing beep as tail marker
        if frame_count == 0:
            # fallback if TTS returned empty audio
            payload = _generate_beep_mulaw(200)
            await ws.send_text(json.dumps({
                "event": "media",
                "streamSid": stream_sid,
                "media": {
                    "payload": payload,
                    "contentType": "audio/x-mulaw;rate=8000",
                    "track": "outbound"
                }
            }))
        logger.debug(f"_send_tts: streamed {frame_count} frames for text len={len(text)}")
    except Exception:
        # fallback beep on error
        payload = _generate_beep_mulaw(150)
        await ws.send_text(json.dumps({
            "event": "media",
            "streamSid": stream_sid,
            "media": {"payload": payload, "contentType": "audio/x-mulaw;rate=8000", "track": "outbound"}
        }))

def _next_agent_utterance(state: dict, user_text: str | None) -> str | None:
    step = state.get('step', 0)
    if step == 0:
        state['step'] = 1
        return "Hi, this is Quoting Fast — you requested auto insurance quotes online. I just wanted to see if we can help you cut that bill down. Who are you with right now for insurance?"
    if user_text:
        if step == 1:
            state['carrier'] = user_text
            state['step'] = 2
            return "Nice. How many cars are you covering right now?"
        if step == 2:
            state['vehicles'] = user_text
            state['step'] = 3
            return "And how long have you been with them?"
        if step == 3:
            state['tenure'] = user_text
            state['step'] = 4
            return "Have you had any new quotes run in the last couple of months?"
        if step == 4:
            state['step'] = 5
            return "And you’re still in the same state, correct?"
        if step == 5:
            state['step'] = 6
            return "Perfect. I’ve got one of our top licensed agents I can bring on to check programs that are saving drivers a ton right now. Want me to connect you?"
        if step == 6:
            state['step'] = 7
            return "Awesome. One moment — you might hear a quick beep while I connect you."
    return None

@router.websocket("/twilio/media")
async def twilio_media(ws: WebSocket):
    await ws.accept()
    logger.debug("WebSocket accepted for media stream")
    stream_sid = None
    stt_ws = None
    state = {"step": 0}
    try:
        while True:
            raw = await ws.receive_text()
            logger.debug(f"Received raw text: {raw}")
            msg = json.loads(raw)
            logger.debug(f"Parsed media message: {msg}")
            event = msg.get("event")
            logger.debug(f"Media event type: {event}, streamSid: {msg.get('start', {}).get('streamSid')}")
            if event == "start":
                stream_sid = msg.get("start", {}).get("streamSid")
                # open STT
                try:
                    stt_ws = await websockets.connect(STT_WS_URL)
                    await stt_ws.send(json.dumps({"config": {"sample_rate": 8000}}))
                except Exception:
                    stt_ws = None
                # initial short beep to confirm audio path
                if stream_sid:
                    await ws.send_text(json.dumps({
                        "event": "media",
                        "streamSid": stream_sid,
                        "media": {
                            "payload": _generate_beep_mulaw(120),
                            "contentType": "audio/x-mulaw;rate=8000",
                            "track": "outbound"
                        }
                    }))
                # opener after beep
                opener = _next_agent_utterance(state, None)
                if opener and stream_sid:
                    await _send_tts(ws, stream_sid, opener)
            elif event == "media":
                # forward inbound to STT
                b64 = msg.get("media", {}).get("payload")
                if stt_ws and b64:
                    try:
                        ulaw = base64.b64decode(b64)
                        pcm16 = audioop.ulaw2lin(ulaw, 2)
                        await stt_ws.send(pcm16)
                    except Exception:
                        pass
                # drain any STT results quickly
                if stt_ws and stream_sid:
                    try:
                        for _ in range(2):
                            reply = await asyncio.wait_for(stt_ws.recv(), timeout=0.001)
                            try:
                                data = json.loads(reply)
                            except Exception:
                                continue
                            text = data.get('text') or ''
                            if text:
                                agent = _next_agent_utterance(state, text)
                                if agent:
                                    await _send_tts(ws, stream_sid, agent)
                    except asyncio.TimeoutError:
                        pass
                    except Exception:
                        pass
            elif event == "stop":
                break
    except Exception:
        pass
    finally:
        try:
            if stt_ws:
                try:
                    await stt_ws.close()
                except Exception:
                    pass
            await ws.close()
        except Exception:
            pass

