# OpenCode Studio

OpenCode Studio is a config-driven, multi-agent AI development platform built on top of the OpenCode server.

## Project Vision
OpenCode Studio aims to provide a premium, visual interface for managing AI agents, prompts, and workflows, allowing users to build complex multi-agent systems without a traditional database.

## Phase 1: Foundation (Complete)
We have successfully integrated with the OpenCode server and explored its real-time event system.

### Prerequisites
1. **OpenCode Server**:
   ```bash
   opencode serve
   ```
2. **Dependencies**:
   ```bash
   pip install opencode-ai[aiohttp] httpx
   ```

### Running the Client
To run the enhanced real-time chat client developed in Phase 1:

```bash
# Navigate to the Phase 1 code directory
cd tasks/phase_1/code_test

# Run the chat client (requires OpenCode server running)
python realtime_chat.py [optional_workdir_path]
```

### Documentation
- **[Task Checklist](task.md)**: Overall project progress.
- **[Implementation Roadmap](implement.md)**: Detailed design and phases.
- **[Phase 1 Discovery](tasks/phase_1/README.md)**: In-depth technical details on events, tools, and permissions.

---
*Built with ❤️ for OpenCode AI enthusiasts.*