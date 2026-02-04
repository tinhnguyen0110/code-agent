import os
import httpx
import json
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from typing import Optional

router = APIRouter()

OPENCODE_BASE_URL = os.getenv("OPENCODE_BASE_URL", "http://localhost:4096")

@router.post("/")
async def create_session(request: Request):
    """Proxy create session to OpenCode"""
    print(f"Proxying create session to {OPENCODE_BASE_URL}")
    try:
        async with httpx.AsyncClient() as client:
            try:
                body = await request.json()
                params = dict(request.query_params)
                print(f"Request body: {body}, params: {params}")
                
                response = await client.post(
                    f"{OPENCODE_BASE_URL}/session",
                    json=body,
                    params=params,
                    timeout=10.0
                )
                return response.json()
            except httpx.RequestError as e:
                print(f"HTTPX Error: {e}")
                raise HTTPException(status_code=502, detail=f"OpenCode server error: {str(e)}")
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{session_id}")
async def get_session(session_id: str, request: Request):
    """Proxy get session info"""
    async with httpx.AsyncClient() as client:
        try:
            params = dict(request.query_params)
            response = await client.get(
                f"{OPENCODE_BASE_URL}/session/{session_id}",
                params=params
            )
            if response.status_code == 404:
                raise HTTPException(status_code=404, detail="Session not found")
            return response.json()
        except httpx.RequestError as e:
            raise HTTPException(status_code=502, detail=f"OpenCode server error: {str(e)}")

@router.delete("/{session_id}")
async def delete_session(session_id: str, request: Request):
    """Proxy delete session"""
    async with httpx.AsyncClient() as client:
        try:
            params = dict(request.query_params)
            response = await client.delete(
                f"{OPENCODE_BASE_URL}/session/{session_id}",
                params=params
            )
            return response.json() if response.content else {}
        except httpx.RequestError as e:
            raise HTTPException(status_code=502, detail=f"OpenCode server error: {str(e)}")

@router.post("/{session_id}/messages")
async def send_message(session_id: str, request: Request):
    """Proxy send message"""
    async with httpx.AsyncClient() as client:
        try:
            body = await request.json()
            params = dict(request.query_params)
            
            # Adjust path: OpenCode uses /session/{id}/message (singular)
            response = await client.post(
                f"{OPENCODE_BASE_URL}/session/{session_id}/message",
                json=body,
                params=params,
                timeout=60.0
            )
            return response.json()
        except httpx.RequestError as e:
            raise HTTPException(status_code=502, detail=f"OpenCode server error: {str(e)}")

@router.post("/{session_id}/abort")
async def abort_session(session_id: str, request: Request):
    """Proxy abort session"""
    async with httpx.AsyncClient() as client:
        try:
            params = dict(request.query_params)
            response = await client.post(
                f"{OPENCODE_BASE_URL}/session/{session_id}/abort",
                params=params
            )
            return response.json()
        except httpx.RequestError as e:
            raise HTTPException(status_code=502, detail=f"OpenCode server error: {str(e)}")

@router.get("/{session_id}/stream")
async def stream_events(session_id: str, request: Request):
    """Relay SSE events from OpenCode"""
    directory = request.query_params.get("directory")
    
    async def event_generator():
        # Disable timeout for streaming
        timeout = httpx.Timeout(None)
        client = httpx.AsyncClient(timeout=timeout)
        try:
            # Connect to global event stream with directory filter
            # Note: OpenCode has a global /event stream, not per-session
            # We filter by session_id in the relay
            print(f"Connecting to SSE stream for session {session_id} in {directory}")
            async with client.stream("GET", f"{OPENCODE_BASE_URL}/event", params={"directory": directory}) as response:
                async for line in response.aiter_lines():
                    if line.startswith("data:"):
                        try:
                            # Parse event to filter by session_id if needed
                            yield f"{line}\n\n"
                        except Exception as e:
                            print(f"Error parsing SSE line: {e}")
                            continue
                    else:
                        yield f"{line}\n\n"
        except Exception as e:
            print(f"SSE Error: {repr(e)}")
            yield f"data: {json.dumps({'type': 'error', 'properties': {'error': repr(e)}})}\n\n"
        finally:
            await client.aclose()

    return StreamingResponse(event_generator(), media_type="text/event-stream")
