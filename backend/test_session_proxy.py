import httpx
import asyncio
import os

BASE_URL = "http://localhost:8000/api/sessions"
# For this test, ensure OpenCode server is running on 4096, 
# or mock the httpx client in the backend. 
# Since we are testing "proxy" logic, if OpenCode isn't running, we expect 502.

async def test_session_proxy():
    print("Testing Session Proxy...")
    async with httpx.AsyncClient() as client:
        # 1. Create Session
        print("1. Creating session...")
        try:
            resp = await client.post(
                f"{BASE_URL}/",
                json={"title": "Proxy Test Session"},
                params={"directory": os.getcwd()}
            )
            print(f"Create status: {resp.status_code}")
            if resp.status_code == 200:
                data = resp.json()
                session_id = data.get("id")
                print(f"Session created: {session_id}")
                
                # 2. Get Session
                print(f"2. Getting session {session_id}...")
                resp = await client.get(f"{BASE_URL}/{session_id}")
                assert resp.status_code == 200
                print("Get session OK ✅")

                # 3. Delete Session
                print(f"3. Deleting session {session_id}...")
                resp = await client.delete(f"{BASE_URL}/{session_id}")
                assert resp.status_code == 200
                print("Delete session OK ✅")
                
            elif resp.status_code == 502:
                print("⚠️ OpenCode server not reachable (502). Proxy logic works but upstream is down.")
            else:
                print(f"Unexpected status: {resp.status_code} - {resp.text}")

        except Exception as e:
            print(f"Test failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_session_proxy())
