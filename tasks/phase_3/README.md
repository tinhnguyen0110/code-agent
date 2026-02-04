# Phase 3: Config Management UI 🎛️

**Timeline**: Week 5-6 (Completed: 2026-02-04)

---

## 📖 Overview

Phase 3 focused on converting the file-based configuration system into a visual **Config Management UI**. We built a Single Page Application (SPA) using **Next.js** that interacts with our FastAPI backend to manage Agents, Skills, Prompts, and Workflows.

---

## 🏗️ Technical Architecture

### Tech Stack
| Component | Technology | Reasoning |
|-----------|------------|-----------|
| **Framework** | Next.js 14+ (App Router) | Standard for modern React; simplified routing. |
| **Styling** | Tailwind CSS | Rapid UI development; consistent design system. |
| **State** | React Query (TanStack) | Handles server state, caching, and background refetching. |
| **Editor** | Monaco Editor | Provides VS Code-like experience for Markdown/JSON editing. |
| **Icons** | Lucide React | Clean, consistent SVG icons. |

### Component Architecture

#### 1. Form Pattern (`AgentForm`, `PromptForm`)
We utilized a consistent pattern for all editors:
- **State**: Local React state for form inputs (`useState`).
- **Sync**: `useEffect` to sync local state with fetched backend data.
- **Mutation**: React Query `useMutation` to handle Create/Update operations.
- **Optimistic UI**: Simple loading states during mutations.

#### 2. Editor Integration
We integrated `@monaco-editor/react` for a rich editing experience:
```tsx
<Editor
  defaultLanguage="markdown"
  value={content}
  onChange={handleContentChange}
  options={{ minimap: { enabled: false } }}
/>
```
This allows us to support syntax highlighting for System Prompts (Markdown) and Workflows (JSON).

---

## 🔌 API & State Management

### API Client (`lib/api.ts`)
We created a lightweight wrapper around `fetch` to handle base URLs and error parsing:

```typescript
export const api = {
  get: async <T>(endpoint: string): Promise<T> => { ... },
  post: async <T>(endpoint: string, data: any): Promise<T> => { ... },
  // ... put, delete
};
```

### React Query Hooks
We use React Query to manage server state. Example from `AgentListPage`:

```tsx
// Fetching
const { data: agents } = useQuery({
  queryKey: ['agents'],
  queryFn: () => api.get<Agent[]>('/api/agents'),
});

// Mutating
const deleteMutation = useMutation({
  mutationFn: (name: string) => api.delete(`/api/agents/${name}`),
  onSuccess: () => {
    // Auto-refetch the list
    queryClient.invalidateQueries({ queryKey: ['agents'] });
  },
});
```
This ensures the UI is always in sync with the backend files.

---

## ✨ Module Details

### 1. Agent Editor (`/agents`)
- **Key Feature**: Split configuration. Metadata (Model, Temp) is in a form, while instructions are in a Monaco code editor.
- **Challenge**: Mapping the flat backend structure to a partitioned UI.

### 2. Prompt Template Editor (`/prompts`)
- **Innovation**: Real-time variable detection.
- **Regex Logic**: `\{\{([^}]+)\}\}` extracts variables like `{{code}}` and creates dynamic input fields for testing.
- **Live Preview**: Instantly renders the markdown with substituted variables.

### 3. Skill Editor (`/skills`)
- **Tooling**: Allows assigning "tools" (strings) to a skill.
- **Linking**: Dropdown to select a Prompt Template to associate with the skill.

### 4. Workflow Editor (`/workflows`)
- **Current State**: JSON-based editor (Schema V1).
- **Execution**: Includes a "Run" button that hits the `/execute` stub endpoint.
- **Future**: Will replace JSON editor with a Visual Node Graph in Phase 6.

---

## 📝 Key Learnings & Challenges

### Browser Environment
The automated **Browser Agent** failed to run due to missing environment variables (`$HOME`) in the isolated tool context.
- **Solution**: We fell back to manual verification using `curl` and requesting the user to verify in their local browser.

### Backend-Frontend Sync
- **Issue**: Backend `httpx` timeout (5s) caused issues with long-polling/SSE.
- **Fix**: Updated backend to use `timeout=None` for streaming endpoints.

### Next.js Dev Server
- **Issue**: Port conflicts when restarting the dev server (`EADDRINUSE: 3000`).
- **Fix**: Used `taskkill /F /IM node.exe` to ensure clean restarts.

---

## 🔮 Roadmap to Phase 4

With Phase 3 complete, we are ready for **Phase 4: Chat UI**.
- **Goal**: Build `src/app/chat`
- **Tech**: SSE (Server-Sent Events) for real-time token streaming.
- **UI**: Message bubbles, Code block rendering, Tool call and Reasoning visualization.
