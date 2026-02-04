# Phase 2: Backend API - No Database ✅ COMPLETED

**Timeline**: Week 3-4 (Completed: 2026-02-04)

---

## Overview

Phase 2 focused on building a **stateless, file-based FastAPI backend** that manages OpenCode Studio configurations and proxies session interactions to the OpenCode server. This architecture ensures that the user is always in control of their data (stored as readable files) and that the backend remains lightweight and zero-dependency.

---

## 🏗️ Architecture

### Design Philosophy
- **No Database**: All state is stored in `~/.opencode-studio/` as human-readable files (Markdown, JSON, YAML).
- **Stateless**: The backend does not maintain session state; it proxies requests to the OpenCode server.
- **Config-Driven**: Behavior is defined by the config files, which can be version-controlled by the user.

### Tech Stack
- **Framework**: `FastAPI` (Python)
- **Server**: `Uvicorn`
- **HTTP Client**: `httpx` (Async)
- **Real-time**: SSE (Server-Sent Events) Relay

---

## 📂 Configuration Structure

All configurations are stored in the user's home directory:

```
~/.opencode-studio/
├── agents/             # Agent definitions
│   └── default.md      # Markdown with YAML frontmatter
├── skills/             # Tool/Skill definitions
│   └── code-analysis.json
├── prompts/            # Prompt templates
│   └── code-review.md
└── workflows/          # Orchestrator workflows
    └── refactor-flow.json
```

---

## 🔌 API Reference

### 1. Agents, Skills, Prompts, Workflows (CRUD)

| Resource | Method | Endpoint | Description |
|----------|--------|----------|-------------|
| **Agents** | GET | `/api/agents` | List all agents |
| | GET | `/api/agents/{name}` | Get specific agent |
| | POST | `/api/agents/{name}` | Create/Update agent |
| | DELETE | `/api/agents/{name}` | Delete agent |
| **Skills** | GET | `/api/skills` | List all skills |
| ... | ... | ... | (Standard CRUD) |
| **Prompts** | GET | `/api/prompts` | List all prompts |
| ... | ... | ... | (Standard CRUD) |
| **Workflows**| POST | `/api/workflows/{name}/execute`| Execute a workflow (Stub) |

### 2. Session Proxy

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/sessions` | Create a new session (Proxies to OpenCode) |
| POST | `/api/sessions/{id}/messages` | Send a message to a session |
| POST | `/api/sessions/{id}/abort` | Abort a running session |
| DELETE | `/api/sessions/{id}` | Delete a session |

### 3. Real-time Streaming

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/sessions/{id}/stream` | SSE Stream. Relays events (`message.part.updated`, etc.) from OpenCode. |

---

## 🛠️ Verification Scripts

We created several scripts to verify the backend's functionality:

1.  **`test_comprehensive.py`**:
    *   Verifies **ALL** endpoints (Health, CRUD for all resources, Session Proxy, Abort).
    *   Command: `.venv\Scripts\python test_comprehensive.py`

2.  **`test_sse_relay.py`**:
    *   Verifies the real-time SSE relay.
    *   Connects to stream, sends a message, and asserts receipt of token events.
    *   Command: `.venv\Scripts\python test_sse_relay.py`

---

## 📝 Key Learnings

1.  **SSE Timeouts**: `httpx` has a default read timeout of 5 seconds. For SSE streaming, we explicitly set `timeout=None` to allow long-lived connections.
2.  **Redirects**: FastAPI automatically redirects URLs without trailing slashes (e.g., `/api/agents` -> `/api/agents/`). Clients must follow redirects (e.g., `httpx.AsyncClient(follow_redirects=True)`).
3.  **Proxying**: When proxying to OpenCode, we must forward query parameters (like `directory`) to ensure the OpenCode server operates in the correct context.

---

## Next Steps

Proceed to **Phase 3: Config Management UI** to build the React frontend that interacts with these APIs.
