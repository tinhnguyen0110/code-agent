# 🗺️ OpenCode Studio - Project Roadmap (Simplified)

## Triết lý thiết kế

> **"Config-driven, không database, user controls everything via UI"**

- ✅ **File-based config** - JSON, YAML, Markdown (giống IDE/CLI)
- ✅ **No database** - Tất cả config lưu trong files
- ✅ **User-defined orchestration** - Multi-agent setup qua prompts, không hardcode
- ✅ **Visual config editor** - UI để edit config files trực tiếp
- ✅ **Portable** - Copy folder config là xong

---

## 📁 Cấu trúc Config (File-based)

```
~/.opencode-studio/              # Hoặc ./project/.opencode-studio/
├── config.json                  # Main config
├── agents/
│   ├── coder.md                 # Agent definition
│   ├── reviewer.md
│   ├── planner.md
│   └── orchestrator.md          # 🔑 User-defined orchestrator agent
├── skills/
│   ├── code-writing.json
│   ├── code-review.json
│   └── testing.json
├── prompts/
│   ├── templates/
│   │   ├── task-analysis.md
│   │   ├── code-review.md
│   │   └── orchestration.md     # 🔑 Orchestration prompt template
│   └── snippets/
│       └── common.md
├── workflows/
│   ├── review-and-fix.json      # User-defined workflow
│   └── full-development.json
└── sessions/                    # Session history (optional, local SQLite or JSON)
    └── session_xxx.json
```

---

## 📊 Project Phases Overview (Simplified)

```
┌─────────────────────────────────────────────────────────────────────────┐
│  Phase 1: Foundation (Week 1-2)                                         │
│  ├── Setup OpenCode Server                                              │
│  ├── Python SDK integration                                             │
│  └── Basic chat test                                                    │
├─────────────────────────────────────────────────────────────────────────┤
│  Phase 2: Backend API - No Database (Week 3-4)                          │
│  ├── FastAPI server (stateless)                                         │
│  ├── File-based config management                                       │
│  ├── Session proxy to OpenCode                                          │
│  └── SSE streaming relay                                                │
├─────────────────────────────────────────────────────────────────────────┤
│  Phase 3: Config Management UI (Week 5-6)                               │
│  ├── Agent editor (markdown)                                            │
│  ├── Skill editor (JSON)                                                │
│  ├── Prompt template editor                                             │
│  └── Config file sync                                                   │
├─────────────────────────────────────────────────────────────────────────┤
│  Phase 4: Chat UI + Real-time (Week 7-8)                                │
│  ├── Chat interface                                                     │
│  ├── Agent selector                                                     │
│  ├── Streaming responses                                                │
│  └── Session management                                                 │
├─────────────────────────────────────────────────────────────────────────┤
│  Phase 5: User-Defined Multi-Agent (Week 9-10)                          │
│  ├── Orchestrator agent (user-configurable)                             │
│  ├── Workflow config UI                                                 │
│  ├── Prompt-based routing                                               │
│  └── Agent chaining via prompts                                         │
├─────────────────────────────────────────────────────────────────────────┤
│  Phase 6: Visual Flow Editor (Week 11-12)                               │
│  ├── Drag-drop workflow builder                                         │
│  ├── Generate orchestration prompts                                     │
│  └── Test & debug workflows                                             │
└─────────────────────────────────────────────────────────────────────────┘
```

---

# Phase 1: Foundation 🏗️
**Timeline**: Week 1-2

## Step 1.1: Setup OpenCode Server
**Duration**: 2-3 days

### Tasks:
- [ ] Install OpenCode
- [ ] Run `opencode serve`
- [ ] Test health endpoint
- [ ] Docker setup

### Deliverables:
- ✅ OpenCode server on port 4096
- ✅ Dockerfile working

---

## Step 1.2: Python SDK Test
**Duration**: 2-3 days

### Tasks:
- [ ] Install `opencode-ai` SDK
- [ ] Create/Send/Receive/Delete session
- [ ] Understand SSE events
- [ ] Test với file `opencode_basic.py`

### Deliverables:
- ✅ SDK integration working
- ✅ Understand event flow

### ✓ Checkpoint 1
```
□ OpenCode server running
□ Python SDK connected
□ Basic chat working
```

---

# Phase 2: Backend API (No Database) 🔧
**Timeline**: Week 3-4

## Kiến trúc: Stateless + File Config

```
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Backend                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │   Config    │  │   Session   │  │    SSE      │        │
│  │   Manager   │  │    Proxy    │  │   Relay     │        │
│  │ (file-based)│  │ (to OpenCode)│ │             │        │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘        │
└─────────┼────────────────┼────────────────┼────────────────┘
          │                │                │
          ▼                ▼                ▼
    ~/.opencode-studio/   OpenCode        Frontend
        (config files)     Server          (SSE)
```

## Step 2.1: Project Setup
**Duration**: 1 day

### Project Structure:
```
backend/
├── app/
│   ├── main.py
│   ├── config.py
│   │
│   ├── api/
│   │   ├── health.py
│   │   ├── sessions.py      # Proxy to OpenCode
│   │   ├── agents.py        # CRUD config files
│   │   ├── skills.py
│   │   ├── prompts.py
│   │   └── workflows.py
│   │
│   ├── services/
│   │   ├── opencode_client.py
│   │   └── config_manager.py  # File-based config
│   │
│   └── models/
│       └── schemas.py
│
├── Dockerfile
└── requirements.txt
```

---

## Step 2.2: Config Manager (File-based)
**Duration**: 2-3 days

### Tasks:
- [ ] Read/Write JSON, YAML, Markdown files
- [ ] Watch file changes
- [ ] Validate config schema
- [ ] Sync to OpenCode config directory

### Config Manager Code:
```python
# services/config_manager.py
import os
import json
import yaml
from pathlib import Path
from watchdog.observers import Observer

class ConfigManager:
    def __init__(self, config_dir: str = "~/.opencode-studio"):
        self.config_dir = Path(config_dir).expanduser()
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
    # ─────────────────────────────────────────────
    # Agents (Markdown files)
    # ─────────────────────────────────────────────
    def list_agents(self) -> list[dict]:
        """List all agent configs"""
        agents_dir = self.config_dir / "agents"
        agents = []
        
        for file in agents_dir.glob("*.md"):
            agent = self.parse_agent_markdown(file)
            agents.append(agent)
        
        return agents
    
    def get_agent(self, name: str) -> dict:
        """Get single agent config"""
        file = self.config_dir / "agents" / f"{name}.md"
        if not file.exists():
            raise FileNotFoundError(f"Agent {name} not found")
        return self.parse_agent_markdown(file)
    
    def save_agent(self, name: str, config: dict) -> None:
        """Save agent config as markdown"""
        file = self.config_dir / "agents" / f"{name}.md"
        content = self.generate_agent_markdown(config)
        file.write_text(content)
        
        # Sync to OpenCode config
        self.sync_to_opencode(name, content)
    
    def delete_agent(self, name: str) -> None:
        """Delete agent config"""
        file = self.config_dir / "agents" / f"{name}.md"
        if file.exists():
            file.unlink()
    
    def parse_agent_markdown(self, file: Path) -> dict:
        """Parse agent markdown with YAML frontmatter"""
        content = file.read_text()
        
        # Split frontmatter and body
        parts = content.split("---", 2)
        if len(parts) >= 3:
            frontmatter = yaml.safe_load(parts[1])
            system_prompt = parts[2].strip()
        else:
            frontmatter = {}
            system_prompt = content
        
        return {
            "name": file.stem,
            "model": frontmatter.get("model", "anthropic/claude-sonnet-4"),
            "temperature": frontmatter.get("temperature", 0),
            "maxIterations": frontmatter.get("maxIterations", 20),
            "tools": frontmatter.get("tools", {}),
            "permissions": frontmatter.get("permissions", {}),
            "systemPrompt": system_prompt,
        }
    
    def generate_agent_markdown(self, config: dict) -> str:
        """Generate markdown from config"""
        frontmatter = {
            "model": config.get("model"),
            "temperature": config.get("temperature", 0),
            "maxIterations": config.get("maxIterations", 20),
            "tools": config.get("tools", {}),
            "permissions": config.get("permissions", {}),
        }
        
        return f"""---
{yaml.dump(frontmatter, default_flow_style=False)}---

{config.get("systemPrompt", "")}
"""
    
    def sync_to_opencode(self, name: str, content: str) -> None:
        """Sync agent to OpenCode config directory"""
        opencode_dir = Path("~/.config/opencode/agents").expanduser()
        opencode_dir.mkdir(parents=True, exist_ok=True)
        
        target = opencode_dir / f"{name}.md"
        target.write_text(content)
    
    # ─────────────────────────────────────────────
    # Skills (JSON files)
    # ─────────────────────────────────────────────
    def list_skills(self) -> list[dict]:
        skills_dir = self.config_dir / "skills"
        return [
            json.loads(f.read_text())
            for f in skills_dir.glob("*.json")
        ]
    
    def save_skill(self, name: str, config: dict) -> None:
        file = self.config_dir / "skills" / f"{name}.json"
        file.write_text(json.dumps(config, indent=2))
    
    # ─────────────────────────────────────────────
    # Workflows (JSON files)
    # ─────────────────────────────────────────────
    def list_workflows(self) -> list[dict]:
        workflows_dir = self.config_dir / "workflows"
        return [
            json.loads(f.read_text())
            for f in workflows_dir.glob("*.json")
        ]
    
    def save_workflow(self, name: str, config: dict) -> None:
        file = self.config_dir / "workflows" / f"{name}.json"
        file.write_text(json.dumps(config, indent=2))
    
    # ─────────────────────────────────────────────
    # Prompts (Markdown files)
    # ─────────────────────────────────────────────
    def list_prompts(self) -> list[dict]:
        prompts_dir = self.config_dir / "prompts" / "templates"
        return [
            {"name": f.stem, "content": f.read_text()}
            for f in prompts_dir.glob("*.md")
        ]
    
    def save_prompt(self, name: str, content: str) -> None:
        file = self.config_dir / "prompts" / "templates" / f"{name}.md"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content)
```

### Deliverables:
- ✅ ConfigManager class
- ✅ CRUD for agents, skills, workflows, prompts
- ✅ Auto-sync to OpenCode

---

## Step 2.3: API Endpoints
**Duration**: 2-3 days

### Tasks:
- [ ] Session proxy (pass-through to OpenCode)
- [ ] Config CRUD endpoints
- [ ] SSE relay

### API Endpoints:
```python
# ─────────────────────────────────────────────
# Sessions (Proxy to OpenCode)
# ─────────────────────────────────────────────
POST   /api/sessions                    # → OpenCode
GET    /api/sessions                    # → OpenCode
GET    /api/sessions/{id}               # → OpenCode
DELETE /api/sessions/{id}               # → OpenCode
POST   /api/sessions/{id}/messages      # → OpenCode
GET    /api/sessions/{id}/messages      # → OpenCode
POST   /api/sessions/{id}/abort         # → OpenCode
GET    /api/sessions/{id}/stream        # SSE relay

# ─────────────────────────────────────────────
# Agents (File-based)
# ─────────────────────────────────────────────
GET    /api/agents                      # List agent files
GET    /api/agents/{name}               # Read agent file
POST   /api/agents                      # Create agent file
PUT    /api/agents/{name}               # Update agent file
DELETE /api/agents/{name}               # Delete agent file

# ─────────────────────────────────────────────
# Skills (File-based)
# ─────────────────────────────────────────────
GET    /api/skills
POST   /api/skills
PUT    /api/skills/{name}
DELETE /api/skills/{name}

# ─────────────────────────────────────────────
# Prompts (File-based)
# ─────────────────────────────────────────────
GET    /api/prompts
POST   /api/prompts
PUT    /api/prompts/{name}
DELETE /api/prompts/{name}

# ─────────────────────────────────────────────
# Workflows (File-based)
# ─────────────────────────────────────────────
GET    /api/workflows
POST   /api/workflows
PUT    /api/workflows/{name}
DELETE /api/workflows/{name}
POST   /api/workflows/{name}/execute    # Execute workflow
```

### Deliverables:
- ✅ All endpoints working
- ✅ Config files created/updated
- ✅ SSE streaming relay

### ✓ Checkpoint 2
```
□ FastAPI server running
□ Config files CRUD working
□ Session proxy to OpenCode
□ SSE relay working
□ No database required
```

---

# Phase 3: Config Management UI 🎛️
**Timeline**: Week 5-6

## Step 3.1: Agent Editor
**Duration**: 2-3 days

### Tasks:
- [ ] Agent list view
- [ ] Agent form (name, model, temperature)
- [ ] System prompt editor (Monaco/CodeMirror)
- [ ] Tools checkboxes
- [ ] Permissions radio buttons
- [ ] Preview generated markdown
- [ ] Save to file

### UI Mockup:
```
┌─────────────────────────────────────────────────────────────┐
│  Agents                                        [+ New Agent]│
├─────────────────────────────────────────────────────────────┤
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐          │
│  │ coder   │ │reviewer │ │ planner │ │orchestr│          │
│  │ ✓ Active│ │ ✓ Active│ │ ✓ Active│ │ ✓ Active│          │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘          │
├─────────────────────────────────────────────────────────────┤
│  Edit: coder                                                │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Name: [coder          ]                              │   │
│  │ Model: [anthropic/claude-sonnet-4    ▼]             │   │
│  │ Temperature: [0.0 ═══════════════════○]             │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │ System Prompt:                                       │   │
│  │ ┌─────────────────────────────────────────────────┐ │   │
│  │ │ You are an expert software developer...         │ │   │
│  │ │                                                 │ │   │
│  │ │ ## Guidelines                                   │ │   │
│  │ │ - Write clean code                             │ │   │
│  │ │ - Follow best practices                        │ │   │
│  │ └─────────────────────────────────────────────────┘ │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │ Tools:  ☑ read  ☑ edit  ☑ bash  ☑ glob  ☑ grep   │   │
│  │ Perms:  edit: ○allow ●ask ○deny                    │   │
│  │         bash: ○allow ●ask ○deny                    │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  [Preview Markdown]  [Test Agent]  [Save]  [Cancel]        │
└─────────────────────────────────────────────────────────────┘
```

### Deliverables:
- ✅ Agent list + CRUD UI
- ✅ System prompt editor
- ✅ Tools/Permissions config
- ✅ Save to file

---

## Step 3.2: Prompt Template Editor
**Duration**: 2-3 days

### Tasks:
- [ ] Template list
- [ ] Markdown editor với syntax highlighting
- [ ] Variable detection ({{variable}})
- [ ] Variable inputs for testing
- [ ] Live preview

### UI Mockup:
```
┌─────────────────────────────────────────────────────────────┐
│  Prompt Templates                           [+ New Template]│
├──────────────────────────┬──────────────────────────────────┤
│  Templates               │  Editor                          │
│  ├── task-analysis.md    │  ┌────────────────────────────┐  │
│  ├── code-review.md      │  │ # Code Review Template     │  │
│  ├── orchestration.md ◄──│  │                            │  │
│  └── bug-fix.md          │  │ Review the following code: │  │
│                          │  │ {{code}}                   │  │
│                          │  │                            │  │
│                          │  │ Focus on:                  │  │
│                          │  │ - {{focus_areas}}          │  │
│                          │  │                            │  │
│                          │  └────────────────────────────┘  │
│                          ├──────────────────────────────────┤
│                          │  Variables:                      │
│                          │  code: [textarea           ]     │
│                          │  focus_areas: [security, perf]   │
│                          ├──────────────────────────────────┤
│                          │  Preview:                        │
│                          │  ┌────────────────────────────┐  │
│                          │  │ Review the following code: │  │
│                          │  │ function hello() {...}     │  │
│                          │  │ Focus on: security, perf   │  │
│                          │  └────────────────────────────┘  │
│                          │                    [Save] [Test] │
└──────────────────────────┴──────────────────────────────────┘
```

### Deliverables:
- ✅ Prompt template editor
- ✅ Variable detection
- ✅ Live preview

---

## Step 3.3: Skill Editor
**Duration**: 1-2 days

### Tasks:
- [ ] Skill list
- [ ] JSON editor hoặc form
- [ ] Assign tools
- [ ] Link to prompt templates

### Skill Format:
```json
{
  "name": "code-review",
  "displayName": "Code Review",
  "description": "Review code for quality and issues",
  "tools": {
    "read": true,
    "edit": false,
    "bash": false,
    "glob": true,
    "grep": true
  },
  "promptTemplate": "code-review",
  "contextFiles": [],
  "tags": ["review", "quality"]
}
```

### Deliverables:
- ✅ Skill CRUD UI
- ✅ Link to prompt templates

### ✓ Checkpoint 3
```
□ Agent editor working
□ Prompt template editor working
□ Skill editor working
□ All saves to config files
□ Auto-sync to OpenCode
```

---

# Phase 4: Chat UI + Real-time 💬
**Timeline**: Week 7-8

## Step 4.1: Chat Interface
**Duration**: 3-4 days

### Tasks:
- [ ] Chat window component
- [ ] Message list (user/assistant)
- [ ] Markdown rendering
- [ ] Code syntax highlighting
- [ ] Message input
- [ ] Agent selector dropdown

### UI Mockup:
```
┌─────────────────────────────────────────────────────────────┐
│  Chat                     Agent: [coder ▼]    [New Session] │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ 👤 User                                              │   │
│  │ Write a function to calculate fibonacci             │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ 🤖 Assistant (coder)                                │   │
│  │ I'll create a fibonacci function for you:           │   │
│  │                                                     │   │
│  │ ```python                                           │   │
│  │ def fibonacci(n):                                   │   │
│  │     if n <= 1:                                      │   │
│  │         return n                                    │   │
│  │     return fibonacci(n-1) + fibonacci(n-2)         │   │
│  │ ```                                                 │   │
│  │                                                     │   │
│  │ 🔧 Tool: edit (file: fib.py)                       │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────┐ [Send]│
│  │ Type your message...                             │       │
│  └─────────────────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

### Deliverables:
- ✅ Chat UI working
- ✅ Agent selector
- ✅ Message rendering

---

## Step 4.2: Real-time Streaming
**Duration**: 2-3 days

### Tasks:
- [ ] SSE connection management
- [ ] Streaming text display
- [ ] Tool call indicators
- [ ] Status indicators (thinking, typing)
- [ ] Abort button

### SSE Handler:
```typescript
// lib/sse.ts
export function useSessionStream(sessionId: string) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [status, setStatus] = useState<'idle' | 'busy'>('idle');
  const [streamingContent, setStreamingContent] = useState('');
  
  useEffect(() => {
    const eventSource = new EventSource(
      `${API_URL}/api/sessions/${sessionId}/stream`
    );
    
    eventSource.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      switch (data.type) {
        case 'session.status':
          setStatus(data.data.status);
          if (data.data.status === 'idle') {
            setStreamingContent('');
          }
          break;
          
        case 'message.updated':
          // Update message list
          updateMessages(data.data);
          break;
          
        case 'part.updated':
          // Streaming text
          if (data.data.type === 'text') {
            setStreamingContent(prev => prev + data.data.text);
          }
          break;
      }
    };
    
    return () => eventSource.close();
  }, [sessionId]);
  
  return { messages, status, streamingContent };
}
```

### Deliverables:
- ✅ Real-time streaming
- ✅ Status indicators
- ✅ Abort functionality

---

## Step 4.3: Session Management
**Duration**: 1-2 days

### Tasks:
- [ ] Session list sidebar
- [ ] Create new session
- [ ] Switch sessions
- [ ] Delete session
- [ ] Session history (recent)

### Deliverables:
- ✅ Session list UI
- ✅ Session CRUD

### ✓ Checkpoint 4
```
□ Chat interface complete
□ Real-time streaming working
□ Agent selector working
□ Session management working
□ Responsive design
```

---

# Phase 5: User-Defined Multi-Agent 🎭
**Timeline**: Week 9-10

## Concept: Orchestration via Prompts

> **Key insight**: Thay vì code orchestration logic, user định nghĩa **Orchestrator Agent** với system prompt hướng dẫn cách điều phối các agents khác.

### Cách hoạt động:

```
┌─────────────────────────────────────────────────────────────┐
│  User Request: "Review and fix bugs in auth.py"            │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  ORCHESTRATOR AGENT (user-defined)                         │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ System Prompt:                                       │   │
│  │ "You are an orchestrator. Analyze tasks and         │   │
│  │  delegate to appropriate agents:                     │   │
│  │  - @coder: for writing/fixing code                  │   │
│  │  - @reviewer: for code review                        │   │
│  │  - @planner: for planning complex tasks             │   │
│  │                                                     │   │
│  │  Output format:                                      │   │
│  │  DELEGATE: @agent_name                              │   │
│  │  TASK: <task description>                           │   │
│  │  CONTEXT: <relevant context>"                       │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  Output: "DELEGATE: @reviewer                              │
│           TASK: Review auth.py for bugs                    │
│           CONTEXT: User wants to fix authentication bugs"  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  Backend parses output → Routes to @reviewer agent         │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  REVIEWER AGENT                                             │
│  Output: "Found 3 bugs in auth.py: ..."                    │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  Back to ORCHESTRATOR                                       │
│  "Review complete. DELEGATE: @coder                        │
│   TASK: Fix the 3 bugs found by reviewer..."               │
└─────────────────────────────────────────────────────────────┘
```

---

## Step 5.1: Orchestrator Agent Template
**Duration**: 2 days

### Tasks:
- [ ] Create orchestrator agent template
- [ ] Define delegation format
- [ ] Document available agents
- [ ] User can customize behavior

### Orchestrator Agent Markdown:
```markdown
---
model: anthropic/claude-sonnet-4
temperature: 0.3
maxIterations: 30
tools:
  read: true
  edit: false
  bash: false
  glob: true
  grep: true
permissions:
  edit: deny
  bash: deny
---

# Orchestrator Agent

You are an intelligent task orchestrator. Your job is to analyze user requests and delegate tasks to specialized agents.

## Available Agents

{{available_agents}}

## Instructions

1. **Analyze** the user's request
2. **Plan** which agent(s) should handle it
3. **Delegate** using the format below
4. **Coordinate** multi-step tasks

## Delegation Format

When delegating to an agent, use this EXACT format:

```
DELEGATE: @agent_name
TASK: Clear description of what the agent should do
CONTEXT: Any relevant context from previous steps
```

## Multi-Step Tasks

For complex tasks requiring multiple agents:

```
STEP 1:
DELEGATE: @planner
TASK: Create implementation plan
---
STEP 2 (after step 1):
DELEGATE: @coder
TASK: Implement based on plan
---
STEP 3 (after step 2):
DELEGATE: @reviewer
TASK: Review implementation
```

## Decision Guidelines

- **Code changes** → @coder
- **Code review** → @reviewer  
- **Planning/Architecture** → @planner
- **Simple questions** → Answer directly, no delegation

## Current Context

User request: {{user_request}}
Previous results: {{previous_results}}
```

### Deliverables:
- ✅ Orchestrator template
- ✅ User-editable via UI

---

## Step 5.2: Delegation Parser
**Duration**: 2-3 days

### Tasks:
- [ ] Parse orchestrator output
- [ ] Extract DELEGATE, TASK, CONTEXT
- [ ] Route to specified agent
- [ ] Collect results
- [ ] Feed back to orchestrator

### Parser Code:
```python
# services/delegation_parser.py
import re
from dataclasses import dataclass
from typing import Optional, List

@dataclass
class Delegation:
    agent: str
    task: str
    context: Optional[str] = None

class DelegationParser:
    """Parse orchestrator output to extract delegations"""
    
    DELEGATION_PATTERN = r"""
        DELEGATE:\s*@(\w+)\s*\n
        TASK:\s*(.+?)(?:\n|$)
        (?:CONTEXT:\s*(.+?)(?:\n|$))?
    """
    
    def parse(self, output: str) -> List[Delegation]:
        """Parse orchestrator output for delegations"""
        delegations = []
        
        pattern = re.compile(self.DELEGATION_PATTERN, re.VERBOSE | re.DOTALL)
        matches = pattern.findall(output)
        
        for match in matches:
            agent, task, context = match
            delegations.append(Delegation(
                agent=agent.strip(),
                task=task.strip(),
                context=context.strip() if context else None,
            ))
        
        return delegations
    
    def has_delegation(self, output: str) -> bool:
        """Check if output contains delegation"""
        return "DELEGATE:" in output


class MultiAgentExecutor:
    """Execute multi-agent workflows based on orchestrator decisions"""
    
    def __init__(self, opencode_client, config_manager):
        self.client = opencode_client
        self.config = config_manager
        self.parser = DelegationParser()
    
    async def execute(
        self,
        user_request: str,
        max_iterations: int = 10,
    ) -> dict:
        """Execute user request with orchestrator"""
        
        results = []
        iteration = 0
        
        # Start with orchestrator
        current_input = user_request
        
        while iteration < max_iterations:
            iteration += 1
            
            # Call orchestrator
            orchestrator_output = await self.call_agent(
                agent="orchestrator",
                task=current_input,
                context=self.format_results(results),
            )
            
            # Parse for delegations
            delegations = self.parser.parse(orchestrator_output)
            
            if not delegations:
                # No more delegations, we're done
                return {
                    "final_output": orchestrator_output,
                    "steps": results,
                    "iterations": iteration,
                }
            
            # Execute delegations
            for delegation in delegations:
                agent_result = await self.call_agent(
                    agent=delegation.agent,
                    task=delegation.task,
                    context=delegation.context,
                )
                
                results.append({
                    "agent": delegation.agent,
                    "task": delegation.task,
                    "output": agent_result,
                })
            
            # Feed results back to orchestrator
            current_input = f"""
Previous delegations completed:
{self.format_results(results[-len(delegations):])}

Original request: {user_request}

What's next?
"""
        
        return {
            "final_output": "Max iterations reached",
            "steps": results,
            "iterations": iteration,
        }
    
    async def call_agent(
        self,
        agent: str,
        task: str,
        context: Optional[str] = None,
    ) -> str:
        """Call a specific agent"""
        
        # Build prompt
        prompt = task
        if context:
            prompt = f"Context:\n{context}\n\nTask:\n{task}"
        
        # Create session with agent
        session = await self.client.session.create()
        
        # Send message
        await self.client.session.chat(
            id=session.id,
            parts=[{"type": "text", "text": prompt}],
        )
        
        # Wait for response
        output = await self.wait_for_completion(session.id)
        
        return output
    
    def format_results(self, results: list) -> str:
        """Format results for context"""
        if not results:
            return "No previous results"
        
        formatted = []
        for i, r in enumerate(results, 1):
            formatted.append(f"""
### Step {i}: @{r['agent']}
**Task:** {r['task']}
**Output:**
{r['output'][:500]}...
""")
        return "\n".join(formatted)
```

### Deliverables:
- ✅ Delegation parser
- ✅ Multi-agent executor
- ✅ Result aggregation

---

## Step 5.3: Workflow Config UI
**Duration**: 2-3 days

### Tasks:
- [ ] Workflow list
- [ ] Workflow editor (JSON or visual)
- [ ] Define steps
- [ ] Assign agents to steps
- [ ] Test workflow

### Workflow JSON Format:
```json
{
  "name": "code-review-and-fix",
  "description": "Review code and fix issues",
  "trigger": "review and fix",
  "useOrchestrator": true,
  "orchestratorPrompt": "Review the code first, then fix any issues found.",
  "fallbackSteps": [
    {
      "id": "review",
      "agent": "reviewer",
      "promptTemplate": "code-review",
      "outputVar": "review_result"
    },
    {
      "id": "fix",
      "agent": "coder",
      "prompt": "Fix issues: {{review_result.issues}}",
      "condition": "review_result.has_issues"
    }
  ]
}
```

### Deliverables:
- ✅ Workflow config UI
- ✅ Save/Load workflows
- ✅ Test workflow

### ✓ Checkpoint 5
```
□ Orchestrator agent template
□ Delegation parser working
□ Multi-agent execution working
□ Workflow config UI
□ All user-configurable (no code changes needed)
```

---

# Phase 6: Visual Flow Editor 🎨
**Timeline**: Week 11-12

## Step 6.1: Flow Editor UI
**Duration**: 3-4 days

### Tasks:
- [ ] ReactFlow integration
- [ ] Agent node component
- [ ] Condition node
- [ ] Connection edges
- [ ] Node properties panel

### Node Types:
```tsx
// Agent Node
{
  id: 'agent-1',
  type: 'agent',
  data: {
    agent: 'coder',
    prompt: 'Fix the bug',
    outputVar: 'fix_result',
  }
}

// Condition Node
{
  id: 'cond-1',
  type: 'condition',
  data: {
    condition: 'review_result.has_issues',
    trueLabel: 'Has Issues',
    falseLabel: 'All Good',
  }
}

// Start/End Nodes
{
  id: 'start',
  type: 'start',
  data: { label: 'User Request' }
}
```

### UI Mockup:
```
┌─────────────────────────────────────────────────────────────┐
│  Flow Editor: code-review-and-fix              [Save] [Run] │
├───────────────────────────────────┬─────────────────────────┤
│                                   │  Properties             │
│     ┌───────┐                     │  ─────────────────────  │
│     │ START │                     │  Node: reviewer         │
│     └───┬───┘                     │                         │
│         │                         │  Agent: [reviewer ▼]    │
│         ▼                         │                         │
│    ┌─────────┐                    │  Prompt:                │
│    │reviewer │◄─── selected       │  ┌───────────────────┐  │
│    └────┬────┘                    │  │ Review {{code}}   │  │
│         │                         │  │ for quality...    │  │
│         ▼                         │  └───────────────────┘  │
│    ┌─────────┐                    │                         │
│    │ has     │                    │  Output Variable:       │
│    │ issues? │                    │  [review_result      ]  │
│    └────┬────┘                    │                         │
│    Yes/ \No                       │  ─────────────────────  │
│      /   \                        │  Node Palette:          │
│     ▼     ▼                       │  ┌──────┐ ┌──────┐     │
│ ┌──────┐ ┌───┐                    │  │Agent │ │Cond. │     │
│ │coder │ │END│                    │  └──────┘ └──────┘     │
│ └──┬───┘ └───┘                    │  ┌──────┐ ┌──────┐     │
│    │                              │  │Start │ │ End  │     │
│    ▼                              │  └──────┘ └──────┘     │
│  ┌───┐                            │                         │
│  │END│                            │                         │
│  └───┘                            │                         │
└───────────────────────────────────┴─────────────────────────┘
```

### Deliverables:
- ✅ Visual flow editor
- ✅ Drag-drop nodes
- ✅ Node properties

---

## Step 6.2: Flow to Prompt Generator
**Duration**: 2 days

### Tasks:
- [ ] Convert visual flow to orchestrator prompt
- [ ] Generate workflow JSON
- [ ] Validate flow

### Flow → Prompt Conversion:
```python
def flow_to_orchestrator_prompt(flow: dict) -> str:
    """Convert visual flow to orchestrator instructions"""
    
    nodes = flow['nodes']
    edges = flow['edges']
    
    # Build step instructions
    steps = []
    for i, node in enumerate(get_ordered_nodes(nodes, edges)):
        if node['type'] == 'agent':
            steps.append(f"""
Step {i+1}: Delegate to @{node['data']['agent']}
- Task: {node['data']['prompt']}
- Save result as: {node['data'].get('outputVar', f'step{i+1}_result')}
""")
        elif node['type'] == 'condition':
            steps.append(f"""
Step {i+1}: Check condition
- If {node['data']['condition']}: proceed to next step
- Else: skip to step {find_false_branch(node, edges)}
""")
    
    return f"""
# Workflow Instructions

Execute the following steps in order:

{chr(10).join(steps)}

Remember to use the DELEGATE format for each agent call.
"""
```

### Deliverables:
- ✅ Flow to prompt conversion
- ✅ Auto-generate orchestrator prompt

---

## Step 6.3: Test & Debug
**Duration**: 2 days

### Tasks:
- [ ] Run workflow from UI
- [ ] Step-by-step execution view
- [ ] Show agent outputs
- [ ] Debug mode

### Deliverables:
- ✅ Test workflow button
- ✅ Execution visualization
- ✅ Debug output

### ✓ Checkpoint 6 (Final)
```
□ Visual flow editor complete
□ Flow → Prompt generation
□ Test & debug working
□ All features integrated
□ Documentation complete
```

---

# 📋 Final Summary

## Architecture (No Database)

```
┌─────────────────────────────────────────────────────────────┐
│                       Frontend (React)                       │
│  Chat UI │ Agent Editor │ Prompt Studio │ Flow Editor       │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   Backend (FastAPI)                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │ Config Mgr  │  │  Session    │  │ Multi-Agent │         │
│  │ (file-based)│  │   Proxy     │  │  Executor   │         │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘         │
└─────────┼────────────────┼────────────────┼─────────────────┘
          │                │                │
          ▼                ▼                ▼
   Config Files       OpenCode         Orchestrator
   (JSON/MD/YAML)      Server            Agent
```

## Key Differences from Original Plan

| Aspect | Before | After |
|--------|--------|-------|
| **Database** | PostgreSQL + Redis | ❌ File-based only |
| **Multi-agent logic** | Hardcoded in backend | User-defined via prompts |
| **Orchestration** | Code-based router | Orchestrator Agent |
| **Workflows** | Complex state machine | Prompt-based instructions |
| **Config storage** | Database tables | JSON/MD/YAML files |

## File Structure
```
~/.opencode-studio/
├── config.json
├── agents/*.md          # User defines agents
├── skills/*.json
├── prompts/templates/*.md
└── workflows/*.json     # User defines workflows
```

---

## 🚀 Quick Start Milestones

| Week | Milestone | Deliverable |
|------|-----------|-------------|
| 2 | Foundation | OpenCode + SDK working |
| 4 | Backend API | File-based config, session proxy |
| 6 | Config UI | Agent/Prompt editors |
| 8 | Chat UI | Real-time chat working |
| 10 | Multi-Agent | User-defined orchestration |
| 12 | Flow Editor | Visual workflow builder |

---

**All orchestration is user-configurable via prompts - no code changes needed!** 🎯