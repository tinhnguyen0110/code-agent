import asyncio
import httpx
import json
import os

BASE_URL = "http://localhost:8000/api"

async def read_stream(session_id):
    print(f"Connecting to stream for session {session_id}...")
    # Increase timeout for streaming
    timeout = httpx.Timeout(10.0, read=None) 
    async with httpx.AsyncClient(timeout=timeout) as client:
        try:
            async with client.stream("GET", f"{BASE_URL}/sessions/{session_id}/stream", params={"directory": os.getcwd()}) as response:
                print("Stream connected. Waiting for events...")
                async for line in response.aiter_lines():
                        if "message.part.updated" in line:
                             print(f"DEBUG PART: {line[:100]}...") # Print start of part event
                             try:
                                 data = json.loads(line[6:]) # skip 'data: '
                                 props = data.get("properties", {})
                                 part = props.get("part", {})
                                 print(f"PART TYPE: {part.get('type')}")
                                 
                                 if part.get("type") == "text":
                                     print(f"Token: {part.get('delta', '')}")
                                     event_count = getattr(read_stream, "count", 0) + 1
                                     read_stream.count = event_count
                                     if event_count > 5:
                                         print("✅ Confirmed multiple token events received!")
                                         return
                             except Exception as e:
                                 print(f"Error parsing part: {e}")
        except Exception as e:
            print(f"Stream error: {e}")

async def send_message(session_id):
    await asyncio.sleep(2) # Wait for stream to connect
    print("Sending message to trigger events...")
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(
                f"{BASE_URL}/sessions/{session_id}/messages",
                json={
                    "model": {"providerID": "opencode", "modelID": "minimax-m2.1-free"}, 
                    "parts": [{"type": "text", "text": "Hello SSE"}]
                },
                params={"directory": os.getcwd()}
            )
            print(f"Message sent: {resp.status_code}")
            print(f"Message response: {resp.text}")
        except Exception as e:
            print(f"Send message error: {e}")

async def test():
    print("🚀 Testing SSE Streaming Relay...")
    
    # 1. Create Session
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(
                f"{BASE_URL}/sessions/", 
                json={"title": "SSE Test"}, 
                params={"directory": os.getcwd()}
            )
            if resp.status_code != 200:
                 print(f"Failed to create session: {resp.text}")
                 print("⚠️ Ensure OpenCode server is running on port 4096")
                 return
            session_id = resp.json()["id"]
            print(f"Session created: {session_id}")
        except Exception as e:
            print(f"Connection error: {e}")
            return

    # 2. Run Stream and Message in parallel
    try:
        await asyncio.gather(
            read_stream(session_id),
            send_message(session_id)
        )
    except Exception as e:
        print(f"Test loop error: {e}")
    finally:
        # Cleanup
        async with httpx.AsyncClient() as client:
            await client.delete(f"{BASE_URL}/sessions/{session_id}")
            print("Session deleted.")

if __name__ == "__main__":
    asyncio.run(test())
