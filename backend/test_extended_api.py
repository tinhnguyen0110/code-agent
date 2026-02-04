import httpx
import asyncio
import os

BASE_URL = "http://localhost:8000/api"

async def test_extended_api():
    async with httpx.AsyncClient() as client:
        
        # 1. Test Agents (with env default)
        print("\n--- Testing Agents ---")
        agent_config = {
            "model": "anthropic/claude-3-opus", # override default
            "systemPrompt": "Test agent"
        }
        resp = await client.post(f"{BASE_URL}/agents/api-test-agent", json=agent_config)
        print(f"Create Agent: {resp.status_code}")
        
        resp = await client.get(f"{BASE_URL}/agents/api-test-agent")
        data = resp.json()
        print(f"Get Agent Model: {data['model']}")
        assert data['model'] == "anthropic/claude-3-opus"

        # 2. Test Skills
        print("\n--- Testing Skills ---")
        skill_config = {
            "name": "test-skill",
            "description": "A test skill",
            "tools": ["read", "write"],
            "tags": ["test"]
        }
        resp = await client.post(f"{BASE_URL}/skills/test-skill", json=skill_config)
        print(f"Create Skill: {resp.status_code}")
        assert resp.status_code == 200
        
        resp = await client.get(f"{BASE_URL}/skills/test-skill")
        data = resp.json()
        print(f"Get Skill Tools: {data['tools']}")
        assert "read" in data['tools']
        
        # 3. Test Prompts
        print("\n--- Testing Prompts ---")
        prompt_config = {
            "name": "test-prompt",
            "content": "# Test Prompt {{var}}"
        }
        resp = await client.post(f"{BASE_URL}/prompts/test-prompt", json=prompt_config)
        print(f"Create Prompt: {resp.status_code}")
        assert resp.status_code == 200
        
        resp = await client.get(f"{BASE_URL}/prompts/test-prompt")
        data = resp.json()
        print(f"Get Prompt Content: {data['content']}")
        assert "{{var}}" in data['content']

        # 4. Test Workflows
        print("\n--- Testing Workflows ---")
        workflow_config = {
            "name": "test-workflow",
            "description": "Test flow",
            "steps": [
                {"name": "step1", "agent": "coder", "instruction": "do code"}
            ]
        }
        resp = await client.post(f"{BASE_URL}/workflows/test-workflow", json=workflow_config)
        print(f"Create Workflow: {resp.status_code}")
        assert resp.status_code == 200
        
        resp = await client.get(f"{BASE_URL}/workflows/test-workflow")
        data = resp.json()
        print(f"Get Workflow Steps: {len(data['steps'])}")
        assert data['steps'][0]['agent'] == "coder"
        
        print("\n✅ Extended API Verification Complete")

if __name__ == "__main__":
    asyncio.run(test_extended_api())
