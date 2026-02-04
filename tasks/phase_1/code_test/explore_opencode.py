#!/usr/bin/env python3
"""
OpenCode API Explorer
====================
Explore all OpenCode events, tools, permissions, and payloads.
Uses a workdir to test file operations and tool usage.
"""

import asyncio
import json
import os
import sys
import warnings
from pathlib import Path
from typing import Any, Optional
from datetime import datetime

warnings.filterwarnings("ignore", module="pydantic")

try:
    from opencode_ai import AsyncOpencode
except ImportError:
    print("❌ pip install opencode-ai[aiohttp]")
    sys.exit(1)

# Config
BASE_URL = os.getenv("OPENCODE_BASE_URL", "http://localhost:4096")
WORKDIR = Path(os.getenv("OPENCODE_WORKDIR", "D:/Data/AI_CODING/test_workdir"))
LOG_FILE = Path("D:/Data/AI_CODING/opencode_events.log")


def get_attr(obj: Any, key: str, default=None) -> Any:
    """Safely get attribute from object or dict."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def safe_dump(obj: Any) -> dict:
    """Convert object to dict for logging."""
    if obj is None:
        return None
    if isinstance(obj, dict):
        return obj
    if hasattr(obj, "model_dump"):
        try:
            return obj.model_dump()
        except:
            pass
    if hasattr(obj, "__dict__"):
        return {k: v for k, v in obj.__dict__.items() if not k.startswith("_")}
    return {"_raw": str(obj)}


class OpenCodeExplorer:
    def __init__(self):
        self.client: Optional[AsyncOpencode] = None
        self.session_id: Optional[str] = None
        self.all_events: list = []
        self.event_types: set = set()
        self.part_types: set = set()
        
    async def connect(self):
        """Connect to OpenCode server."""
        print(f"🔌 Connecting to {BASE_URL}...")
        self.client = AsyncOpencode(base_url=BASE_URL)
        
        # Ensure workdir exists
        WORKDIR.mkdir(parents=True, exist_ok=True)
        print(f"📁 Workdir: {WORKDIR}")
        
        # Create session with workdir
        session = await self.client.session.create(extra_body={})
        self.session_id = session.id
        print(f"✅ Session: {self.session_id}")
        
    async def close(self):
        """Cleanup."""
        if self.client and self.session_id:
            try:
                await self.client.session.delete(id=self.session_id)
                print("\n👋 Session deleted.")
            except:
                pass
            await self.client.close()
            
    def log_event(self, event: Any):
        """Log event to file and track types."""
        evt_type = get_attr(event, "type")
        props = get_attr(event, "properties")
        part = get_attr(props, "part")
        part_type = get_attr(part, "type")
        
        self.event_types.add(evt_type)
        if part_type:
            self.part_types.add(part_type)
        
        event_data = {
            "timestamp": datetime.now().isoformat(),
            "type": evt_type,
            "properties": safe_dump(props),
        }
        self.all_events.append(event_data)
        
        # Print summary
        print(f"  📨 {evt_type}", end="")
        if part_type:
            print(f" [part.type={part_type}]", end="")
        print()
        
    async def send_and_listen(self, message: str, show_response: bool = True):
        """Send message and collect all events."""
        print(f"\n{'='*60}")
        print(f"📤 Sending: {message[:80]}...")
        print(f"{'='*60}")
        
        stream = await self.client.event.list()
        response_done = asyncio.Event()
        response_text = []
        tools_used = []
        
        async def listener():
            async for event in stream:
                self.log_event(event)
                
                evt_type = get_attr(event, "type")
                props = get_attr(event, "properties")
                part = get_attr(props, "part")
                
                # Capture response text
                if evt_type == "message.part.updated":
                    part_type = get_attr(part, "type")
                    
                    if part_type == "text":
                        delta = get_attr(props, "delta")
                        if delta:
                            response_text.append(str(delta))
                            
                    elif part_type == "tool-call":
                        tool_name = get_attr(part, "name")
                        tool_input = get_attr(part, "input")
                        if tool_name:
                            tools_used.append({
                                "name": tool_name,
                                "input": tool_input
                            })
                            print(f"  🔧 Tool: {tool_name}")
                            
                    elif part_type == "tool-result":
                        tool_name = get_attr(part, "name")
                        output = get_attr(part, "output")
                        print(f"  📋 Result from {tool_name}: {str(output)[:100]}...")
                
                # Check for completion
                if evt_type == "session.status":
                    status = get_attr(get_attr(props, "status"), "type")
                    if status == "idle":
                        response_done.set()
                        return
                        
                elif evt_type == "session.idle":
                    response_done.set()
                    return
        
        task = asyncio.create_task(listener())
        
        # Send message
        await self.client.session.chat(
            id=self.session_id,
            parts=[{"type": "text", "text": message}],
            provider_id="opencode",
            model_id="gpt-5-nano"
        )
        
        # Wait for response
        try:
            await asyncio.wait_for(response_done.wait(), timeout=120.0)
        except asyncio.TimeoutError:
            print("⏱️ Timeout!")
            task.cancel()
        
        task.cancel()
        
        if show_response:
            full_response = "".join(response_text)
            print(f"\n📝 Response ({len(full_response)} chars):")
            print(f"   {full_response[:300]}..." if len(full_response) > 300 else f"   {full_response}")
            
        if tools_used:
            print(f"\n🛠️ Tools used: {len(tools_used)}")
            for t in tools_used[:5]:
                print(f"   - {t['name']}")
                
        return "".join(response_text), tools_used
        
    async def explore(self):
        """Run exploration tests."""
        await self.connect()
        
        print("\n" + "="*60)
        print("🔬 OPENCODE API EXPLORATION")
        print("="*60)
        
        # Test 1: Simple message
        print("\n📌 Test 1: Simple message")
        await self.send_and_listen("Say hello in one sentence.")
        
        # Test 2: Request file read (to trigger read tool)
        print("\n📌 Test 2: File read tool")
        test_file = WORKDIR / "test.txt"
        test_file.write_text("Hello from test file!\nLine 2\nLine 3")
        await self.send_and_listen(f"Read the file at {test_file} and tell me what it contains.")
        
        # Test 3: Request file write (to trigger edit tool)
        print("\n📌 Test 3: File write tool")
        new_file = WORKDIR / "output.txt"
        await self.send_and_listen(f"Create a file at {new_file} with content 'Created by AI'")
        
        # Test 4: Request bash command (to trigger bash tool)
        print("\n📌 Test 4: Bash/command tool")
        await self.send_and_listen(f"List the files in {WORKDIR} using a shell command")
        
        # Test 5: Multi-step reasoning
        print("\n📌 Test 5: Multi-step task")
        await self.send_and_listen(
            f"Read {test_file}, count the lines, and create a summary file at {WORKDIR}/summary.txt"
        )
        
        # Print summary
        print("\n" + "="*60)
        print("📊 EXPLORATION SUMMARY")
        print("="*60)
        
        print(f"\n📨 Event types discovered ({len(self.event_types)}):")
        for et in sorted(self.event_types):
            print(f"   - {et}")
            
        print(f"\n📦 Part types discovered ({len(self.part_types)}):")
        for pt in sorted(self.part_types):
            print(f"   - {pt}")
            
        # Save full log
        LOG_FILE.write_text(json.dumps(self.all_events, indent=2, default=str))
        print(f"\n💾 Full event log saved to: {LOG_FILE}")
        print(f"   Total events: {len(self.all_events)}")
        
        await self.close()


async def main():
    explorer = OpenCodeExplorer()
    try:
        await explorer.explore()
    except KeyboardInterrupt:
        await explorer.close()


if __name__ == "__main__":
    asyncio.run(main())
