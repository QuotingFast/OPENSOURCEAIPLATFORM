import asyncio
import websockets
import json

# This dev tool pretends to be the backend pushing events to the UI via the api WS manager.
# In practice, call events come from Twilio Stream, STT, TTS, and routing services.

async def main():
    uri = "ws://localhost:8000/calls/ws"
    async with websockets.connect(uri) as ws:
        # Our WS endpoint ignores incoming messages; just show how to keep the socket alive
        await ws.send("hello")
        for i in range(1, 6):
            # In real app, you would hit the API to create calls; here we broadcast via REST instead.
            print(f"Simulate call {i} in UI by POST /calls/dial from another process")
            await asyncio.sleep(1)

if __name__ == "__main__":
    asyncio.run(main())

