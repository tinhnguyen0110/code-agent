#!/usr/bin/env python3
"""
OpenCode Real-time Chat Client (Enhanced with Workdir)
========================================================
A command-line interface for chatting with OpenCode models in real-time.
Features: Streaming text, tool call display, reasoning output, token tracking, workdir support.
"""

import asyncio
import os
import sys
import warnings
import httpx
from typing import Optional, Any, Dict, AsyncIterator
from pathlib import Path

# Suppress Pydantic warnings
warnings.filterwarnings("ignore", module="pydantic")

try:
    from opencode_ai import AsyncOpencode
except ImportError:
    print("❌ Please install the OpenCode SDK first:")
    print("   pip install opencode-ai[aiohttp]")
    sys.exit(1)

# Configuration Defaults
DEFAULT_BASE_URL = "http://localhost:4096"
DEFAULT_PROVIDER = "opencode"
DEFAULT_MODEL = "gpt-5-nano"
DEFAULT_WORKDIR = os.getenv("OPENCODE_WORKDIR", None)
SHOW_REASONING = os.getenv("OPENCODE_SHOW_REASONING", "false").lower() == "true"
SHOW_TOOLS = os.getenv("OPENCODE_SHOW_TOOLS", "true").lower() == "true"


def get_attr(obj: Any, key: str, default=None) -> Any:
    """Safely get attribute from object or dict."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


async def sse_stream(base_url: str, workdir: Optional[str] = None) -> AsyncIterator[Dict]:
    """Connect to SSE event stream with optional workdir."""
    import json
    
    url = f"{base_url}/event"
    params = {"directory": workdir} if workdir else {}
    
    async with httpx.AsyncClient(timeout=None) as client:
        async with client.stream("GET", url, params=params) as response:
            async for line in response.aiter_lines():
                if line.startswith("data:"):
                    data_str = line[5:].strip()
                    if data_str:
                        try:
                            yield json.loads(data_str)
                        except json.JSONDecodeError:
                            pass


class ChatClient:
    def __init__(self, workdir: Optional[str] = None):
        self.base_url = os.getenv("OPENCODE_BASE_URL", DEFAULT_BASE_URL)
        self.provider = os.getenv("OPENCODE_DEFAULT_PROVIDER", DEFAULT_PROVIDER)
        self.model = os.getenv("OPENCODE_DEFAULT_MODEL", DEFAULT_MODEL)
        self.workdir = workdir or DEFAULT_WORKDIR
        self.client: Optional[AsyncOpencode] = None
        self.session_id: Optional[str] = None
        self.approved_permissions = set()

    async def connect(self):
        """Initialize client and create session with optional workdir."""
        print(f"🔌 Connecting to {self.base_url}...")
        self.client = AsyncOpencode(base_url=self.base_url)

        try:
            # Health check
            await self.client.get("/", cast_to=str)
            
            if self.workdir:
                Path(self.workdir).mkdir(parents=True, exist_ok=True)
                print(f"📁 Workdir: {self.workdir}")
                
                # Create session with directory param
                async with httpx.AsyncClient(timeout=30.0) as http_client:
                    session_data = {"title": "Chat-Session"}
                    params = {"directory": self.workdir}
                    
                    response = await http_client.post(
                        f"{self.base_url}/session",
                        json=session_data,
                        params=params
                    )
                    
                    if response.status_code == 200:
                        session_result = response.json()
                        self.session_id = session_result.get("id")
                    else:
                        print(f"❌ Session creation failed: {response.status_code} - {response.text}")
                        await self.close()
                        sys.exit(1)
            else:
                session = await self.client.session.create(extra_body={})
                self.session_id = session.id

            print(f"✅ Connected! Session ID: {self.session_id}")
            print(f"🧠 Model: {self.provider}/{self.model}")
            print("-" * 50)
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            await self.close()
            sys.exit(1)

    async def close(self):
        """Cleanup resources."""
        if self.client:
            if self.session_id:
                try:
                    await self.client.session.delete(id=self.session_id)
                    print("\n👋 Session deleted.")
                except Exception:
                    pass
            await self.client.close()

    async def send_message(self, message: str):
        """Send message with workdir context."""
        async with httpx.AsyncClient(timeout=httpx.Timeout(9999, read=None)) as http_client:
            message_body = {
                "parts": [{"type": "text", "text": message}],
                "model": {
                    "providerID": self.provider,
                    "modelID": self.model
                }
            }
            params = {"directory": self.workdir} if self.workdir else {}
            
            response = await http_client.post(
                f"{self.base_url}/session/{self.session_id}/message",
                json=message_body,
                params=params
            )
            
            if response.status_code != 200:
                print(f"❌ Message send failed: {response.status_code}")

    async def reply_to_permission(self, perm_id: str, reply: str = "always"):
        """Send a reply to a permission request."""
        print(f"🔐 Permission Requested: {perm_id} -> Auto-approving ({reply})...", end="", flush=True)
        try:
            async with httpx.AsyncClient(timeout=30.0) as http_client:
                url = f"{self.base_url}/permission/{perm_id}/reply"
                params = {"directory": self.workdir} if self.workdir else {}
                
                resp = await http_client.post(
                    url,
                    json={
                        "reply": reply,
                        "message": "Auto-approved for integration test"
                    },
                    params=params
                )
                if resp.status_code == 200:
                    print(f" ✅")
                else:
                    print(f" ❌ Failed ({resp.status_code})")
        except Exception as e:
            print(f" ❌ Error: {e}")

    async def get_event_stream(self) -> AsyncIterator[Dict]:
        """Get event stream with workdir support."""
        if self.workdir:
            # Use custom SSE stream with workdir
            async for event in sse_stream(self.base_url, self.workdir):
                yield event
        else:
            # Use SDK's event.list()
            async for event in await self.client.event.list():
                # Convert SDK event to dict
                evt_type = get_attr(event, "type")
                props = get_attr(event, "properties")
                yield {"type": evt_type, "properties": props}

    async def chat_loop(self):
        """Main interactive loop."""
        if not self.client:
            await self.connect()

        print("💬 Type your message (or 'exit', 'quit' to stop):")

        while True:
            try:
                user_input = await asyncio.to_thread(input, "\n👤 You: ")
                user_input = user_input.strip()

                if user_input.lower() in ["exit", "quit"]:
                    break
                if not user_input:
                    continue

                response_received = asyncio.Event()

                # State tracking
                stream_state = {
                    "printed_text_header": False,
                    "reasoning_header_printed": False,
                    "accumulated_text": "",
                    "accumulated_reasoning": "",
                    "active_tools": {},
                    "total_tokens": {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0},
                    "total_cost": 0.0,
                }

                async def listener_task():
                    async for event in self.get_event_stream():
                        try:
                            evt_type = event.get("type") if isinstance(event, dict) else get_attr(event, "type")
                            props = event.get("properties", {}) if isinstance(event, dict) else get_attr(event, "properties") or {}
                            part = props.get("part", {}) if isinstance(props, dict) else get_attr(props, "part") or {}

                            # Filter by session
                            sess_id = (
                                (part.get("session_id") if isinstance(part, dict) else get_attr(part, "session_id")) or
                                (props.get("sessionID") if isinstance(props, dict) else get_attr(props, "sessionID")) or
                                (props.get("session_id") if isinstance(props, dict) else get_attr(props, "session_id"))
                            )
                            if sess_id and sess_id != self.session_id:
                                continue

                            # === Handle message.part.updated ===
                            if evt_type == "message.part.updated":
                                part_type = part.get("type") if isinstance(part, dict) else get_attr(part, "type")
                                delta = props.get("delta") if isinstance(props, dict) else get_attr(props, "delta")

                                # --- Text streaming ---
                                if part_type == "text":
                                    synthetic = part.get("synthetic") if isinstance(part, dict) else get_attr(part, "synthetic")
                                    if not synthetic and delta:
                                        if not stream_state["printed_text_header"]:
                                            print("🤖 Assistant: ", end="", flush=True)
                                            stream_state["printed_text_header"] = True
                                        print(str(delta), end="", flush=True)
                                        stream_state["accumulated_text"] += str(delta)

                                # --- Reasoning ---
                                elif part_type == "reasoning":
                                    if delta and SHOW_REASONING:
                                        if not stream_state["reasoning_header_printed"]:
                                            print("\n💭 Thinking: ", end="", flush=True)
                                            stream_state["reasoning_header_printed"] = True
                                        print(str(delta), end="", flush=True)

                                # --- Tool calls ---
                                elif part_type == "tool":
                                    tool_name = part.get("tool") if isinstance(part, dict) else get_attr(part, "tool")
                                    state = part.get("state", {}) if isinstance(part, dict) else get_attr(part, "state") or {}
                                    status = state.get("status") if isinstance(state, dict) else get_attr(state, "status")
                                    tool_input = state.get("input", {}) if isinstance(state, dict) else get_attr(state, "input") or {}
                                    tool_title = state.get("title") if isinstance(state, dict) else get_attr(state, "title")

                                    if SHOW_TOOLS:
                                        if status == "running":
                                            input_preview = self._format_tool_input(tool_input)
                                            print(f"\n   🔧 [{tool_name}] {input_preview}", end="", flush=True)

                                        elif status == "completed":
                                            if tool_title and tool_title != tool_name:
                                                print(f" → {tool_title}", end="", flush=True)
                                            print(f" ✓", flush=True)

                                        elif status == "error":
                                            print(f" ✗ Error", flush=True)

                                # --- Step finish ---
                                elif part_type == "step-finish":
                                    tokens = part.get("tokens", {}) if isinstance(part, dict) else get_attr(part, "tokens") or {}
                                    cost = part.get("cost", 0) if isinstance(part, dict) else get_attr(part, "cost") or 0
                                    stream_state["total_tokens"]["input"] += tokens.get("input", 0)
                                    stream_state["total_tokens"]["output"] += tokens.get("output", 0)
                                    cache = tokens.get("cache", {})
                                    stream_state["total_tokens"]["cache_read"] += cache.get("read", 0)
                                    stream_state["total_tokens"]["cache_write"] += cache.get("write", 0)
                                    stream_state["total_cost"] += cost

                            # === Handle session.status ===
                            elif evt_type == "session.status":
                                status_obj = props.get("status", {}) if isinstance(props, dict) else get_attr(props, "status") or {}
                                status_type = status_obj.get("type") if isinstance(status_obj, dict) else get_attr(status_obj, "type")
                                if status_type in ["idle", "completed", "done"]:
                                    response_received.set()
                                    return

                            # === Handle session.idle ===
                            elif evt_type == "session.idle":
                                response_received.set()
                                return

                            # === Handle session.error ===
                            elif evt_type == "session.error":
                                error = props.get("error") if isinstance(props, dict) else get_attr(props, "error")
                                print(f"\n❌ Session Error: {error}")
                                response_received.set()
                                return

                            # === Handle permission.asked ===
                            elif evt_type == "permission.asked":
                                perm_id = props.get("id") if isinstance(props, dict) else get_attr(props, "id")
                                if perm_id and perm_id not in self.approved_permissions:
                                    self.approved_permissions.add(perm_id)
                                    # Create task to reply without blocking stream
                                    asyncio.create_task(self.reply_to_permission(perm_id))

                        except Exception as e:
                            pass

                task = asyncio.create_task(listener_task())

                # Send message
                await self.send_message(user_input)

                # Wait for response
                try:
                    await asyncio.wait_for(response_received.wait(), timeout=180.0)
                except asyncio.TimeoutError:
                    print("\n[Response Timed Out]")
                    task.cancel()

                # Print summary
                print("")
                if stream_state["total_cost"] > 0:
                    tokens = stream_state["total_tokens"]
                    print(f"   📊 Tokens: {tokens['input']}↓ {tokens['output']}↑ | Cost: ${stream_state['total_cost']:.4f}")

                task.cancel()

            except (KeyboardInterrupt, EOFError):
                break
            except Exception as e:
                print(f"❌ Error: {e}")

        await self.close()

    def _format_tool_input(self, tool_input: Dict) -> str:
        """Format tool input for display."""
        if not tool_input:
            return ""
        if "filePath" in tool_input:
            return os.path.basename(tool_input["filePath"])
        if "path" in tool_input:
            return os.path.basename(tool_input["path"])
        if "command" in tool_input:
            cmd = tool_input["command"]
            return cmd[:40] + "..." if len(cmd) > 40 else cmd
        if "query" in tool_input:
            q = tool_input["query"]
            return f'"{q[:30]}..."' if len(q) > 30 else f'"{q}"'
        for k, v in tool_input.items():
            v_str = str(v)[:30]
            return f"{k}={v_str}"
        return ""


async def main():
    workdir = None
    if len(sys.argv) > 1:
        workdir = sys.argv[1]
        if not os.path.isabs(workdir):
            workdir = os.path.abspath(workdir)
    
    chat = ChatClient(workdir=workdir)
    await chat.chat_loop()


if __name__ == "__main__":
    print("OpenCode Chat Client v2.2 (with Workdir Support)")
    print("=" * 50)
    print("Usage: python realtime_chat.py [workdir]")
    print("Env:   OPENCODE_WORKDIR, OPENCODE_SHOW_REASONING, OPENCODE_SHOW_TOOLS")
    print("")
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
