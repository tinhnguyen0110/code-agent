import os
import json
import yaml
from pathlib import Path
from typing import List, Dict, Optional, Any
from dotenv import load_dotenv

load_dotenv()

class ConfigManager:
    def __init__(self, config_dir: str = "~/.opencode-studio"):
        self.config_dir = Path(config_dir).expanduser()
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        # Ensure subdirectories exist
        (self.config_dir / "agents").mkdir(exist_ok=True)
        (self.config_dir / "skills").mkdir(exist_ok=True)
        (self.config_dir / "workflows").mkdir(exist_ok=True)
        (self.config_dir / "prompts" / "templates").mkdir(parents=True, exist_ok=True)

    # ─────────────────────────────────────────────
    # Agents (Markdown files)
    # ─────────────────────────────────────────────
    def list_agents(self) -> List[Dict[str, Any]]:
        """List all agent configs"""
        agents_dir = self.config_dir / "agents"
        agents = []
        
        for file in agents_dir.glob("*.md"):
            try:
                agent = self.parse_agent_markdown(file)
                agents.append(agent)
            except Exception as e:
                print(f"Error parsing agent {file}: {e}")
        
        return agents
    
    def get_agent(self, name: str) -> Dict[str, Any]:
        """Get single agent config"""
        file = self.config_dir / "agents" / f"{name}.md"
        if not file.exists():
            raise FileNotFoundError(f"Agent {name} not found")
        return self.parse_agent_markdown(file)
    
    def save_agent(self, name: str, config: Dict[str, Any]) -> None:
        """Save agent config as markdown"""
        file = self.config_dir / "agents" / f"{name}.md"
        content = self.generate_agent_markdown(config)
        file.write_text(content, encoding='utf-8')
        
        # Sync to OpenCode config (optional / future)
        # self.sync_to_opencode(name, content)
    
    def delete_agent(self, name: str) -> None:
        """Delete agent config"""
        file = self.config_dir / "agents" / f"{name}.md"
        if file.exists():
            file.unlink()
    
    def parse_agent_markdown(self, file: Path) -> Dict[str, Any]:
        """Parse agent markdown with YAML frontmatter"""
        content = file.read_text(encoding='utf-8')
        
        # Split frontmatter and body
        parts = content.split("---", 2)
        if len(parts) >= 3:
            try:
                frontmatter = yaml.safe_load(parts[1]) or {}
            except yaml.YAMLError:
                frontmatter = {}
            system_prompt = parts[2].strip()
        else:
            frontmatter = {}
            system_prompt = content.strip()
        
        return {
            "name": file.stem,
            "model": frontmatter.get("model", os.getenv("OPENCODE_DEFAULT_MODEL", "anthropic/claude-sonnet-4")),
            "temperature": frontmatter.get("temperature", 0),
            "maxIterations": frontmatter.get("maxIterations", 20),
            "tools": frontmatter.get("tools", {}),
            "permissions": frontmatter.get("permissions", {}),
            "systemPrompt": system_prompt,
        }
    
    def generate_agent_markdown(self, config: Dict[str, Any]) -> str:
        """Generate markdown from config"""
        frontmatter = {
            "model": config.get("model", os.getenv("OPENCODE_DEFAULT_MODEL", "anthropic/claude-sonnet-4")),
            "temperature": config.get("temperature", 0),
            "maxIterations": config.get("maxIterations", 20),
            "tools": config.get("tools", {}),
            "permissions": config.get("permissions", {}),
        }
        
        return f"""---
{yaml.dump(frontmatter, default_flow_style=False)}---

{config.get("systemPrompt", "")}
"""

    # ─────────────────────────────────────────────
    # Skills (JSON files)
    # ─────────────────────────────────────────────
    def list_skills(self) -> List[Dict[str, Any]]:
        skills_dir = self.config_dir / "skills"
        skills = []
        for f in skills_dir.glob("*.json"):
            try:
                skills.append(json.loads(f.read_text(encoding='utf-8')))
            except json.JSONDecodeError:
                pass
        return skills
    
    def get_skill(self, name: str) -> Dict[str, Any]:
        file = self.config_dir / "skills" / f"{name}.json"
        if not file.exists():
            raise FileNotFoundError(f"Skill {name} not found")
        return json.loads(file.read_text(encoding='utf-8'))

    def save_skill(self, name: str, config: Dict[str, Any]) -> None:
        file = self.config_dir / "skills" / f"{name}.json"
        file.write_text(json.dumps(config, indent=2), encoding='utf-8')

    def delete_skill(self, name: str) -> None:
        file = self.config_dir / "skills" / f"{name}.json"
        if file.exists():
            file.unlink()

    # ─────────────────────────────────────────────
    # Workflows (JSON files)
    # ─────────────────────────────────────────────
    def list_workflows(self) -> List[Dict[str, Any]]:
        workflows_dir = self.config_dir / "workflows"
        workflows = []
        for f in workflows_dir.glob("*.json"):
            try:
                workflows.append(json.loads(f.read_text(encoding='utf-8')))
            except json.JSONDecodeError:
                pass
        return workflows
    
    def get_workflow(self, name: str) -> Dict[str, Any]:
        file = self.config_dir / "workflows" / f"{name}.json"
        if not file.exists():
            raise FileNotFoundError(f"Workflow {name} not found")
        return json.loads(file.read_text(encoding='utf-8'))

    def save_workflow(self, name: str, config: Dict[str, Any]) -> None:
        file = self.config_dir / "workflows" / f"{name}.json"
        file.write_text(json.dumps(config, indent=2), encoding='utf-8')

    def delete_workflow(self, name: str) -> None:
        file = self.config_dir / "workflows" / f"{name}.json"
        if file.exists():
            file.unlink()

    # ─────────────────────────────────────────────
    # Prompts (Markdown files)
    # ─────────────────────────────────────────────
    def list_prompts(self) -> List[Dict[str, str]]:
        prompts_dir = self.config_dir / "prompts" / "templates"
        return [
            {"name": f.stem, "content": f.read_text(encoding='utf-8')}
            for f in prompts_dir.glob("*.md")
        ]
    
    def get_prompt(self, name: str) -> Dict[str, str]:
        file = self.config_dir / "prompts" / "templates" / f"{name}.md"
        if not file.exists():
            raise FileNotFoundError(f"Prompt {name} not found")
        return {"name": file.stem, "content": file.read_text(encoding='utf-8')}

    def save_prompt(self, name: str, content: str) -> None:
        file = self.config_dir / "prompts" / "templates" / f"{name}.md"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content, encoding='utf-8')
    
    def delete_prompt(self, name: str) -> None:
        file = self.config_dir / "prompts" / "templates" / f"{name}.md"
        if file.exists():
            file.unlink()
