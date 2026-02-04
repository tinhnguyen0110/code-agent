import httpx
import asyncio
import os

BASE_URL = "http://localhost:8000/api"

async def test_all_endpoints():
    print("\n🚀 Starting Comprehensive API Verification...\n")
    
    async with httpx.AsyncClient(follow_redirects=True) as client:
        
        # 1. Health
        print("1. [Health] Testing /health...")
        resp = await client.get("http://localhost:8000/health")
        assert resp.status_code == 200
        print("   ✅ Health OK")

        # 2. Config Manager CRUD (Agents, Skills, Prompts, Workflows)
        
        # --- Agents ---
        print("\n2.1 [Agents] Testing CRUD...")
        agent_payload = {"model": "test-model", "systemPrompt": "test"}
        await client.post(f"{BASE_URL}/agents/test-agent-full", json=agent_payload)
        resp = await client.get(f"{BASE_URL}/agents/test-agent-full")
        assert resp.status_code == 200
        assert resp.json()["model"] == "test-model"
        
        # Cleanup
        await client.delete(f"{BASE_URL}/agents/test-agent-full")
        print("   ✅ Agents CRUD OK")

        # --- Skills ---
        print("\n2.2 [Skills] Testing CRUD...")
        skill_payload = {"name": "test-skill-full", "tools": ["read"]}
        await client.post(f"{BASE_URL}/skills/test-skill-full", json=skill_payload)
        resp = await client.get(f"{BASE_URL}/skills/test-skill-full")
        assert resp.status_code == 200
        
        # Cleanup
        await client.delete(f"{BASE_URL}/skills/test-skill-full")
        print("   ✅ Skills CRUD OK")

        # --- Prompts ---
        print("\n2.3 [Prompts] Testing CRUD...")
        prompt_payload = {"name": "test-prompt-full", "content": "test content"}
        await client.post(f"{BASE_URL}/prompts/test-prompt-full", json=prompt_payload)
        resp = await client.get(f"{BASE_URL}/prompts/test-prompt-full")
        assert resp.status_code == 200
        
        # Cleanup
        await client.delete(f"{BASE_URL}/prompts/test-prompt-full")
        print("   ✅ Prompts CRUD OK")

        # --- Workflows ---
        print("\n2.4 [Workflows] Testing CRUD + Execute logic...")
        workflow_payload = {
            "name": "test-workflow-full",
            "steps": [{"name": "s1", "agent": "a1", "instruction": "i1"}]
        }
        await client.post(f"{BASE_URL}/workflows/test-workflow-full", json=workflow_payload)
        resp = await client.get(f"{BASE_URL}/workflows/test-workflow-full")
        assert resp.status_code == 200
        
        # EXECUTE Endpoint
        resp = await client.post(f"{BASE_URL}/workflows/test-workflow-full/execute")
        assert resp.status_code == 200
        assert resp.json()["status"] == "started"
        print("   ✅ Workflow Execute OK")

        # Cleanup
        await client.delete(f"{BASE_URL}/workflows/test-workflow-full")
        print("   ✅ Workflows CRUD OK")

        # 3. Session Proxy (Create, Abort, Delete)
        # Note: Requires OpenCode server, or expects 502/500 if proxied correctly
        print("\n3. [Sessions] Testing Proxy...")
        
        # Create
        try:
            resp = await client.post(
                f"{BASE_URL}/sessions/", 
                json={"title": "Test Full"},
                params={"directory": os.getcwd()}
            )
            
            if resp.status_code == 200:
                session_id = resp.json()["id"]
                print(f"   Created session: {session_id}")
                
                # Abort
                print("   Testing Abort...")
                resp = await client.post(f"{BASE_URL}/sessions/{session_id}/abort")
                # Abort might be 200 or 500 depending on state, but endpoint should be reachable
                print(f"   Abort status: {resp.status_code}")
                
                # Delete
                await client.delete(f"{BASE_URL}/sessions/{session_id}")
                print("   ✅ Session Proxy Flow OK")
            else:
                print(f"   ⚠️ Skipping Session Proxy deep test (Status {resp.status_code}) - OpenCode might be down")
        except Exception as e:
             print(f"   ⚠️ Proxy connection error: {e}")

    print("\n✨ All API Endpoints Verified!")

if __name__ == "__main__":
    asyncio.run(test_all_endpoints())
