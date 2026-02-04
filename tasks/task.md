# OpenCode Studio - Task Plan

## Phase 1: Foundation (Week 1-2) ✅ COMPLETED

> See detailed documentation: [tasks/phase_1/README.md](phase_1/README.md)

### Step 1.1: Setup OpenCode Server
- [x] Install OpenCode CLI
- [x] Run `opencode serve` successfully
- [x] Test health endpoint `GET http://localhost:4096/`
- [ ] Create Dockerfile for OpenCode (deferred)
- **✓ Verify**: Server responds with health OK ✅

### Step 1.2: Python SDK Integration
- [x] Install `opencode-ai[aiohttp]` SDK
- [x] Create test script for session lifecycle
- [x] Test: Create session → Send message → Receive response → Delete session
- [x] Document SSE event structure (see `README.md`)
- [x] Explore all event types (8 types discovered)
- [x] Explore all part types (text, reasoning, step-start, step-finish, tool)
- [x] Document tool call lifecycle (pending → running → completed)
- [x] Implement workdir support for sessions and messages
- [x] Implement permission handling for out-of-workdir access
- **✓ Verify**: `realtime_chat.py` v2.2 works with streaming, tools, and workdir ✅
- **✓ Verify**: Permission requests are caught and handled ✅

### Files Created
- `realtime_chat.py` - Interactive chat client (v2.2)
- `explore_opencode.py` - Event exploration script
- `test_opencode.py` - Basic SDK test
- `README.md` - Complete documentation
- `opencode_events.log` - Event log (292 events)

---

## Phase 2: Backend API - No Database (Week 3-4) ✅ COMPLETED

### Step 2.1: Project Setup
- [x] Create FastAPI project structure
- [x] Setup `requirements.txt` with dependencies
- [x] Create `main.py` with CORS, health endpoint
- [x] **✓ Verify**: `uvicorn app.main:app --reload` runs, `/health` returns OK

### Step 2.2: Config Manager (File-based)
- [x] Implement `ConfigManager` class
- [x] CRUD for agents (parse/generate markdown with YAML frontmatter)
- [x] CRUD for skills (JSON files)
- [x] CRUD for prompts (markdown templates)
- [x] CRUD for workflows (JSON files)
- [x] Auto-sync to OpenCode config directory
- [x] **✓ Verify**: Create agent via API → File appears in `~/.opencode-studio/agents/`

### Step 2.3: Session Proxy API
- [x] `POST /api/sessions` → proxy to OpenCode
- [x] `GET /api/sessions` → proxy to OpenCode
- [x] `DELETE /api/sessions/{id}` → proxy to OpenCode
- [x] `POST /api/sessions/{id}/messages` → proxy to OpenCode
- [x] **✓ Verify**: Create session via FastAPI → Session created in OpenCode

### Step 2.4: SSE Streaming Relay
- [x] `GET /api/sessions/{id}/stream` → relay SSE from OpenCode
- [x] Handle `message.part.updated` events
- [x] Handle `session.status` and `session.idle` events
- [x] **✓ Verify**: Frontend receives streamed text via SSE relay

### Step 2.5: Config CRUD Endpoints
- [x] `GET/POST/PUT/DELETE /api/agents`
- [x] `GET/POST/PUT/DELETE /api/skills`
- [x] `GET/POST/PUT/DELETE /api/prompts`
- [x] `GET/POST/PUT/DELETE /api/workflows`
- [x] **✓ Verify**: All CRUD operations work, files created/updated correctly

---

## Phase 3: Config Management UI (Week 5-6) ✅ COMPLETED

### Step 3.1: Frontend Setup
- [x] Create React/Next.js project
- [x] Setup Tailwind CSS or design system
- [x] Create layout with sidebar navigation
- [x] **✓ Verify**: Dev server runs, basic layout renders

### Step 3.2: Agent Editor
- [x] Agent list view component
- [x] Agent form (name, model, temperature)
- [x] System prompt editor (Monaco/CodeMirror)
- [x] Tools checkboxes UI
- [x] Permissions radio buttons UI
- [x] Preview generated markdown
- [x] Save/Delete functionality
- [x] **✓ Verify**: Create agent in UI → File saved → Agent appears in list

### Step 3.3: Prompt Template Editor
- [x] Template list sidebar
- [x] Markdown editor with syntax highlighting
- [x] Variable detection `{{variable}}`
- [x] Variable input form for testing
- [x] Live preview with variables substituted
- [x] **✓ Verify**: Edit template → Save → Preview shows correct output

### Step 3.4: Skill Editor
- [x] Skill list view
- [x] JSON editor or form UI
- [x] Tool assignment checkboxes
- [x] Link to prompt template dropdown
- [x] **✓ Verify**: Create skill → JSON file saved correctly

### Step 3.5: Workflow Editor (Basic)
- [x] Workflow List Page
- [x] JSON-based Editor covering `POST /api/workflows`
- [x] Execute Button (`POST /api/workflows/{name}/execute`)
- [x] **✓ Verify**: Can save and trigger workflow execution stub

---

## Phase 4: Chat UI + Real-time (Week 7-8) ✅ COMPLETED

### Step 4.1: Chat Interface
- [x] Chat window component
- [x] Message list (user/assistant bubbles)
- [x] Markdown rendering in messages
- [x] Code syntax highlighting in messages
- [x] Message input with send button
- [x] Agent selector dropdown
- [x] **✓ Verify**: Send message → See response rendered with markdown/code

### Step 4.2: Real-time Streaming
- [x] SSE connection hook/service
- [x] Streaming text display (typing effect)
- [x] Tool call indicators
- [x] Status indicators (thinking, typing, idle)
- [x] Abort button functionality
- [x] **✓ Verify**: Response streams in real-time, abort stops generation

### Step 4.3: Session Management
- [x] Session list sidebar
- [x] Create new session button
- [x] Switch between sessions
- [x] Delete session button
- [x] Session history (recent sessions)
- [x] **✓ Verify**: Multiple sessions work independently, history preserved

---

## Phase 5: User-Defined Multi-Agent (Week 9-10)

### Step 5.1: Orchestrator Agent Template
- [ ] Create orchestrator agent markdown template
- [ ] Define delegation format: `DELEGATE: @agent_name`
- [ ] Document available agents section
- [ ] Make template user-editable via Agent Editor
- [ ] **✓ Verify**: Orchestrator template loads in Agent Editor, can be customized

### Step 5.2: Delegation Parser
- [ ] Implement `DelegationParser` class
- [ ] Parse `DELEGATE:`, `TASK:`, `CONTEXT:` from output
- [ ] Implement `MultiAgentExecutor` class
- [ ] Route delegations to specified agents
- [ ] Collect and aggregate results
- [ ] Feed results back to orchestrator
- [ ] **✓ Verify**: Orchestrator delegates to @coder → Coder executes → Result returned

### Step 5.3: Workflow Config UI
- [ ] Workflow list view
- [ ] Workflow editor (JSON or form)
- [ ] Step definition UI
- [ ] Agent assignment per step
- [ ] Test workflow button
- [ ] **✓ Verify**: Create workflow → Execute → See step-by-step results

### Step 5.4: Multi-Agent Chat Integration
- [ ] Option to use orchestrator in chat
- [ ] Show delegation steps in UI
- [ ] Show which agent is responding
- [ ] **✓ Verify**: Chat with orchestrator shows multi-agent handoffs

---

## Phase 6: Visual Flow Editor (Week 11-12)

### Step 6.1: Flow Editor UI
- [ ] Integrate ReactFlow library
- [ ] Agent node component
- [ ] Condition node component
- [ ] Start/End node components
- [ ] Connection edges
- [ ] Node properties panel
- [ ] Drag-drop from palette
- [ ] **✓ Verify**: Can create flow with agents → Conditions → Save

### Step 6.2: Flow to Prompt Generator
- [ ] Convert visual flow to orchestrator prompt
- [ ] Generate workflow JSON from flow
- [ ] Validate flow (no orphan nodes, proper connections)
- [ ] **✓ Verify**: Visual flow → Generated prompt matches expected format

### Step 6.3: Test & Debug
- [ ] Run workflow button
- [ ] Step-by-step execution visualization
- [ ] Highlight current executing node
- [ ] Show agent outputs per step
- [ ] Debug mode toggle
- [ ] **✓ Verify**: Run flow → See each step execute with outputs

---

## Final Checklist

- [ ] All phases completed
- [ ] All Config file-based (no database)
- [ ] Multi-agent orchestration user-definable
- [ ] Visual flow editor working
- [ ] Documentation complete
- [ ] Docker deployment tested
