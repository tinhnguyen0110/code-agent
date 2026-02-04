from app.services.config_manager import ConfigManager
import json

def test_config_manager():
    cm = ConfigManager(config_dir="~/.opencode-studio-test")
    
    # 1. Test Agents
    print("Testing Agent CRUD...")
    agent_config = {
        "model": "anthropic/claude-3-opus",
        "temperature": 0.5,
        "systemPrompt": "You are a test agent."
    }
    cm.save_agent("test-agent", agent_config)
    
    loaded_agent = cm.get_agent("test-agent")
    assert loaded_agent["model"] == "anthropic/claude-3-opus"
    assert loaded_agent["systemPrompt"] == "You are a test agent."
    
    agents = cm.list_agents()
    assert len(agents) >= 1
    print("Agent CRUD works ✅")
    
    # 2. Test Skills
    print("Testing Skill CRUD...")
    skill_config = {
        "name": "test-skill",
        "tools": ["read", "write"]
    }
    cm.save_skill("test-skill", skill_config)
    loaded_skill = cm.get_skill("test-skill")
    assert loaded_skill["tools"] == ["read", "write"]
    print("Skill CRUD works ✅")
    
    # 3. Test Prompts
    print("Testing Prompt CRUD...")
    cm.save_prompt("test-prompt", "# Hello {{name}}")
    loaded_prompt = cm.get_prompt("test-prompt")
    assert loaded_prompt["content"] == "# Hello {{name}}"
    print("Prompt CRUD works ✅")

    # Cleanup
    cm.delete_agent("test-agent")
    cm.delete_skill("test-skill")
    cm.delete_prompt("test-prompt")
    print("Cleanup works ✅")

if __name__ == "__main__":
    test_config_manager()
