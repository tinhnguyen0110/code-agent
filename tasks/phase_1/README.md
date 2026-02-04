# Phase 1: Foundation ✅ COMPLETED

**Timeline**: Week 1-2 (Completed: 2026-02-04)

---

## Overview

Phase 1 establishes the foundation for OpenCode Studio by setting up the OpenCode server and integrating the Python SDK with real-time event streaming.

---

## Step 1.1: Setup OpenCode Server ✅

### Tasks Completed
- [x] Install OpenCode CLI
- [x] Run `opencode serve` successfully on port 4096
- [x] Test health endpoint `GET http://localhost:4096/`
- [ ] Create Dockerfile (optional, deferred)

### Verification
```bash
opencode serve
# Server running at http://localhost:4096
```

---

## Step 1.2: Python SDK Integration ✅

### Tasks Completed
- [x] Install `opencode-ai[aiohttp]` SDK
- [x] Create session → Send message → Receive response → Delete session
- [x] Understand and document SSE event structure
- [x] Working `realtime_chat.py` with streaming responses
- [x] Working `explore_opencode.py` for event exploration

### Key Files Created

| File | Description |
|------|-------------|
| `realtime_chat.py` | Interactive chat client v2.2 with streaming, tools, workdir |
| `explore_opencode.py` | Event exploration and logging script |
| `test_opencode.py` | Basic SDK test script |
| `README.md` | Complete SDK documentation |
| `opencode_events.log` | Event log (292 events, 5988 lines) |

---

## Event Structure Reference

### Core Structure
```python
event.type        # Event type string
event.properties  # Event payload (NOT event.data!)
```

### Event Types (8 discovered)

| Event | Purpose | Key Properties |
|-------|---------|----------------|
| `server.connected` | SSE connection established | `{}` |
| `message.updated` | Message metadata changed | `info.id`, `info.role`, `info.tokens`, `info.cost` |
| `message.part.updated` | Streaming content chunk | `part.type`, `part.text`, `delta` |
| `session.updated` | Session info changed | `info.id`, `info.parentID` |
| `session.status` | Session state change | `status.type` ("busy", "idle") |
| `session.idle` | Session completed | `session_id` |
| `file.edited` | File was modified | file path info |
| `file.watcher.updated` | File watcher event | file path info |

### Part Types (5 discovered)

| Part Type | Description | Key Fields |
|-----------|-------------|------------|
| `text` | Response text (streaming) | `text`, `delta`, `synthetic` |
| `reasoning` | Model thinking/reasoning | `text`, `delta` |
| `step-start` | Step began | `id` |
| `step-finish` | Step completed | `tokens`, `cost`, `reason` |
| `tool` | Tool call with lifecycle | `tool`, `call_id`, `state` |

---

## Tool Call Payload Reference

### Tool State Lifecycle: `pending → running → completed/error`

### 1. Pending (tool initiated)
```json
{
  "type": "message.part.updated",
  "properties": {
    "part": {
      "type": "tool",
      "tool": "read",
      "call_id": "call_xxx",
      "state": {
        "status": "pending",
        "input": {}
      }
    }
  }
}
```

### 2. Running (tool executing)
```json
{
  "properties": {
    "part": {
      "type": "tool",
      "tool": "read",
      "state": {
        "status": "running",
        "input": {"filePath": "D:\\path\\to\\file.txt"},
        "time": {"start": 1770195118131}
      }
    }
  }
}
```

### 3. Completed (tool finished)
```json
{
  "properties": {
    "part": {
      "type": "tool",
      "tool": "read",
      "state": {
        "status": "completed",
        "input": {"filePath": "..."},
        "output": "<file>\n00001| Hello...\n</file>",
        "metadata": {
          "preview": "Hello from test file!",
          "truncated": false
        },
        "time": {"start": ..., "end": ...},
        "title": "D:\\path\\to\\file.txt"
      }
    }
  }
}
```

---

## Available Tools

| Tool | Description | Input Fields |
|------|-------------|--------------|
| `read` | Read file contents | `filePath` |
| `edit` | Edit/create file | `filePath`, content |
| `bash` | Run shell command | command string |
| `glob` | Find files by pattern | pattern |
| `grep` | Search in files | query, path |
| `fetch` | HTTP request | url, method |
| `dispatch` | Multi-agent delegation | agent, task |

---

## Step-Finish Event (Token/Cost Tracking)

```json
{
  "type": "message.part.updated",
  "properties": {
    "part": {
      "type": "step-finish",
      "reason": "stop",
      "tokens": {
        "input": 10817,
        "output": 14,
        "reasoning": 1,
        "cache": {"read": 480, "write": 0}
      },
      "cost": 0.0042
    }
  }
}
```

---

## Session Completion Detection

Two ways to detect session completion:

```python
# Method 1: session.status event
if event.type == "session.status":
    status_type = event.properties["status"]["type"]
    if status_type == "idle":
        # Session completed

# Method 2: session.idle event (preferred)
if event.type == "session.idle":
    # Session completed
```

---

## Workdir Support

Sessions and messages require `directory` parameter for project context:

### Session Creation
```python
async with httpx.AsyncClient() as client:
    response = await client.post(
        f"{base_url}/session",
        json={"title": "My Session"},
        params={"directory": "/path/to/project"}
    )
```

### Message Sending
```python
response = await client.post(
    f"{base_url}/session/{session_id}/message",
    json={
        "parts": [{"type": "text", "text": "Hello"}],
        "model": {"providerID": "opencode", "modelID": "gpt-5-nano"}
    },
    params={"directory": "/path/to/project"}
)
```

### SSE Event Stream
```python
async with client.stream("GET", f"{base_url}/event", 
                         params={"directory": "/path/to/project"}) as response:
    async for line in response.aiter_lines():
        if line.startswith("data:"):
            event = json.loads(line[5:])
```

---

## realtime_chat.py Features (v2.2)

- ✅ **Streaming text output**: Real-time response display.
- ✅ **Tool call display**: `🔧 [tool] input → title ✓` visualization.
- ✅ **Reasoning display**: Optional thinking output (via `OPENCODE_SHOW_REASONING`).
- ✅ **Token/cost tracking**: Real-time stats from `step-finish` events.
- ✅ **Workdir support**: CLI arg support for project-specific sessions.
- ✅ **Custom SSE stream**: Robust connection with directory param support.
- ✅ **Permission Handling**: Auto-approval for cross-directory tool usage.

### Usage
```bash
# Simple chat
python realtime_chat.py

# With project workdir
python realtime_chat.py D:\Data\AI_CODING\project

# Environment variables
set OPENCODE_BASE_URL=http://localhost:4096
set OPENCODE_WORKDIR=D:\Data\AI_CODING\project
set OPENCODE_SHOW_REASONING=true
set OPENCODE_SHOW_TOOLS=true
```

---

## Key Learnings

| Issue | Root Cause | Solution |
|-------|-----------|----------|
| Empty event data | Accessing `event.data` | Use `event.properties` |
| Duplicate text | Using full text without tracking | Track `printed_len`, use `delta` |
| Missing completion | Only checking `session.status` | Also handle `session.idle` |
| Non-text parts | Not filtering part types | Check `part.type == "text"` |
| Workdir not working | Missing directory param | Add `?directory=` to all APIs |
| SSE not receiving | SDK doesn't pass directory | Custom SSE with httpx |
| Permission blocked | Tool accessing outside workdir | Handle `permission.asked` events |

---

## API Endpoints Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Health check |
| `/session` | POST | Create session |
| `/session/{id}` | GET | Get session info |
| `/session/{id}` | DELETE | Delete session |
| `/session/{id}/message` | POST | Send message |
| `/session/{id}/abort` | POST | Cancel session |
| `/event` | GET | SSE event stream |
| `/permission/{id}/reply` | POST | Respond to permission |

All endpoints accept `?directory=<path>` query parameter.

---

## Next Steps → Phase 2

Phase 2: Backend API (No Database)
- FastAPI server setup
- File-based ConfigManager
- Session proxy to OpenCode
- SSE streaming relay

See [implement.md](../../implement.md) for full roadmap.
