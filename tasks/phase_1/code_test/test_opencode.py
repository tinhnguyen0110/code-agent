#!/usr/bin/env python3
"""
OpenCode Server - Basic Interaction Script
==========================================
Demonstrates basic operations with OpenCode Server using the official Python SDK.

Requirements:
    pip install opencode-ai[aiohttp]

Usage:
    python opencode_basic.py

Make sure OpenCode server is running:
    opencode serve
"""

import asyncio
import os
import sys
from typing import Optional, Dict, Any
from datetime import datetime

# Install: pip install opencode-ai[aiohttp]
try:
    from opencode_ai import AsyncOpencode, Opencode
    import opencode_ai
except ImportError:
    print("❌ Please install the OpenCode SDK first:")
    print("   pip install opencode-ai[aiohttp]")
    sys.exit(1)


# =============================================================================
# Configuration
# =============================================================================

OPENCODE_BASE_URL = os.getenv("OPENCODE_BASE_URL", "http://localhost:4096")
OPENCODE_USERNAME = os.getenv("OPENCODE_USERNAME")
OPENCODE_PASSWORD = os.getenv("OPENCODE_PASSWORD")
OPENCODE_DEFAULT_PROVIDER = os.getenv("OPENCODE_DEFAULT_PROVIDER", "opencode")
OPENCODE_DEFAULT_MODEL = os.getenv("OPENCODE_DEFAULT_MODEL", "gpt-5-nano")


# =============================================================================
# Utility Functions
# =============================================================================

def get_auth_headers() -> Dict[str, str]:
    """Build authentication headers if credentials are set"""
    if OPENCODE_USERNAME and OPENCODE_PASSWORD:
        import base64
        credentials = base64.b64encode(
            f"{OPENCODE_USERNAME}:{OPENCODE_PASSWORD}".encode()
        ).decode()
        return {"Authorization": f"Basic {credentials}"}
    return {}


def print_header(title: str):
    """Print a formatted header"""
    print("\n" + "=" * 60)
    print(f" {title}")
    print("=" * 60)


def print_event(event: Dict[str, Any]):
    """Pretty print an SSE event"""
    event_type = event.get("type", "unknown")
    timestamp = datetime.now().strftime("%H:%M:%S")
    
    if event_type == "session.status":
        status = event.get("data", {}).get("status", "unknown")
        print(f"  [{timestamp}] 📊 Status: {status}")
        
    elif event_type == "message.updated":
        parts = event.get("data", {}).get("parts", [])
        for part in parts:
            if part.get("type") == "text":
                text = part.get("text", "")[:200]
                if text:
                    print(f"  [{timestamp}] 💬 {text}...")
            elif part.get("type") == "tool_use":
                tool_name = part.get("name", "unknown")
                print(f"  [{timestamp}] 🔧 Tool: {tool_name}")
                
    elif event_type == "part.updated":
        # Granular part updates (streaming)
        part = event.get("data", {})
        if part.get("type") == "text":
            text = part.get("text", "")
            if text:
                print(text, end="", flush=True)
    else:
        print(f"  [{timestamp}] 📨 Event: {event_type}")


# =============================================================================
# Synchronous Examples
# =============================================================================

def sync_health_check():
    """Check server health (sync)"""
    print_header("Health Check (Sync)")
    
    client = Opencode(
        base_url=OPENCODE_BASE_URL,
        default_headers=get_auth_headers() or None,
    )
    
    try:
        # Use simple connectivity check to root path
        response = client.get("/", cast_to=str)
        print(f"✅ Server is healthy (accessible)")
        print(f"   URL: {OPENCODE_BASE_URL}")
        # print(f"   Response: {response[:100]}...")
    except opencode_ai.APIConnectionError as e:
        print(f"❌ Cannot connect to server: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        client.close()


def sync_list_sessions():
    """List all sessions (sync)"""
    print_header("List Sessions (Sync)")
    
    client = Opencode(
        base_url=OPENCODE_BASE_URL,
        default_headers=get_auth_headers() or None,
    )
    
    try:
        sessions = client.session.list()
        print(f"📋 Found {len(sessions)} session(s)")
        
        for i, session in enumerate(sessions[:5], 1):  # Show first 5
            session_dict = session.model_dump()
            session_id = session_dict.get("id", "unknown")
            created = session_dict.get("time", {}).get("created", "unknown")
            print(f"   {i}. {session_id} (created: {created})")
            
        if len(sessions) > 5:
            print(f"   ... and {len(sessions) - 5} more")
            
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        client.close()


def sync_create_session() -> Optional[str]:
    """Create a new session (sync)"""
    print_header("Create Session (Sync)")
    
    client = Opencode(
        base_url=OPENCODE_BASE_URL,
        default_headers=get_auth_headers() or None,
    )
    
    try:
        session = client.session.create(extra_body={})
        session_dict = session.model_dump()
        session_id = session_dict.get("id")
        
        print(f"✅ Session created!")
        print(f"   ID: {session_id}")
        
        return session_id
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return None
    finally:
        client.close()


def sync_delete_session(session_id: str):
    """Delete a session (sync)"""
    print_header(f"Delete Session: {session_id}")
    
    client = Opencode(
        base_url=OPENCODE_BASE_URL,
        default_headers=get_auth_headers() or None,
    )
    
    try:
        client.session.delete(id=session_id)
        print(f"✅ Session {session_id} deleted")
    except opencode_ai.NotFoundError:
        print(f"⚠️ Session not found: {session_id}")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        client.close()


# =============================================================================
# Asynchronous Examples (Recommended)
# =============================================================================

async def async_health_check():
    """Check server health (async)"""
    print_header("Health Check (Async)")
    
    client = AsyncOpencode(
        base_url=OPENCODE_BASE_URL,
        default_headers=get_auth_headers() or None,
    )
    
    try:
        # Use simple connectivity check to root path
        response = await client.get("/", cast_to=str)
        print(f"✅ Server is healthy (accessible)")
        print(f"   URL: {OPENCODE_BASE_URL}")
        # print(f"   Response: {response[:100]}...")
    except opencode_ai.APIConnectionError as e:
        print(f"❌ Cannot connect to server: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        await client.close()


async def async_create_session() -> Optional[str]:
    """Create a new session (async)"""
    print_header("Create Session (Async)")
    
    client = AsyncOpencode(
        base_url=OPENCODE_BASE_URL,
        default_headers=get_auth_headers() or None,
    )
    
    try:
        session = await client.session.create(extra_body={})
        session_dict = session.model_dump()
        session_id = session_dict.get("id")
        
        print(f"✅ Session created!")
        print(f"   ID: {session_id}")
        
        return session_id
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return None
    finally:
        await client.close()


async def async_send_message(session_id: str, message: str):
    """
    Send a message to session (async).
    Note: Response is received via SSE events, not returned directly.
    """
    print_header(f"Send Message to Session: {session_id}")
    print(f"📤 Message: {message[:100]}...")
    
    client = AsyncOpencode(
        base_url=OPENCODE_BASE_URL,
        default_headers=get_auth_headers() or None,
    )
    
    try:
        # Send the message
        await client.session.chat(
            id=session_id,
            parts=[{"type": "text", "text": message}],
            provider_id=OPENCODE_DEFAULT_PROVIDER,
            model_id=OPENCODE_DEFAULT_MODEL
        )
        print(f"✅ Message sent! Listening for response...")
        
    except opencode_ai.NotFoundError:
        print(f"❌ Session not found: {session_id}")
    except Exception as e:
        print(f"❌ Error sending message: {e}")
    finally:
        await client.close()


async def async_abort_session(session_id: str):
    """Abort a running session (async)"""
    print_header(f"Abort Session: {session_id}")
    
    client = AsyncOpencode(
        base_url=OPENCODE_BASE_URL,
        default_headers=get_auth_headers() or None,
    )
    
    try:
        await client.session.abort(id=session_id)
        print(f"✅ Session {session_id} aborted")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        await client.close()


async def async_get_messages(session_id: str):
    """Get all messages in a session (async)"""
    print_header(f"Get Messages: {session_id}")
    
    client = AsyncOpencode(
        base_url=OPENCODE_BASE_URL,
        default_headers=get_auth_headers() or None,
    )
    
    try:
        messages = await client.session.messages(id=session_id)
        print(f"📋 Found {len(messages)} message(s)")
        
        for i, msg in enumerate(messages, 1):
            msg_dict = msg.model_dump()
            role = msg_dict.get("role", "unknown")
            parts = msg_dict.get("parts", [])
            
            print(f"\n   [{i}] Role: {role}")
            for part in parts:
                part_type = part.get("type")
                if part_type == "text":
                    text = part.get("text", "")[:200]
                    print(f"       Text: {text}...")
                elif part_type == "tool_use":
                    print(f"       Tool: {part.get('name')}")
                    
    except opencode_ai.NotFoundError:
        print(f"❌ Session not found: {session_id}")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        await client.close()


async def async_stream_events(session_id: str, timeout: float = 60.0):
    """
    Stream SSE events for a session (async).
    This is how you receive responses from the AI.
    """
    print_header(f"Stream Events: {session_id}")
    print(f"⏳ Waiting for events (timeout: {timeout}s)...")
    print("-" * 60)
    
    client = AsyncOpencode(
        base_url=OPENCODE_BASE_URL,
        default_headers=get_auth_headers() or None,
    )
    
    try:
        stream = await client.event.list()
        
        async with asyncio.timeout(timeout):
            async for event in stream:
                event_dict = event.model_dump()
                
                # Filter by session ID
                event_session = event_dict.get("data", {}).get("sessionId")
                if event_session and event_session != session_id:
                    continue
                
                # Print event
                print_event(event_dict)
                
                # Stop when session becomes idle
                if event_dict.get("type") == "session.status":
                    status = event_dict.get("data", {}).get("status")
                    if status == "idle":
                        print("\n" + "-" * 60)
                        print("✅ Session completed (status: idle)")
                        break
                        
    except asyncio.TimeoutError:
        print(f"\n⏰ Timeout after {timeout}s")
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        await client.close()


async def async_send_and_wait(
    session_id: str,
    message: str,
    timeout: float = 120.0
) -> bool:
    """
    Send a message and wait for completion.
    Returns True if completed, False if timeout/error.
    """
    print_header("Send Message and Wait for Response")
    print(f"📤 Session: {session_id}")
    print(f"📤 Message: {message[:100]}...")
    print(f"⏳ Timeout: {timeout}s")
    print("-" * 60)
    
    client = AsyncOpencode(
        base_url=OPENCODE_BASE_URL,
        default_headers=get_auth_headers() or None,
    )
    
    try:
        # Start listening BEFORE sending the message to capture all events
        print("🎧 Starting event listener...")
        stream = await client.event.list()
        
        async def listen_loop():
            print("   (listener loop started)")
            async for event in stream:
                event_dict = event.model_dump()
                # DEBUG: Print everything
                # print(f"DEBUG: {event_dict.get('type')}")
                
                # Filter by session ID if possible
                event_session = event_dict.get("data", {}).get("sessionId")
                if event_session and event_session != session_id:
                    continue
                
                print_event(event_dict)
                
                if event_dict.get("type") == "session.status":
                    status = event_dict.get("data", {}).get("status")
                    if status == "idle":
                        return True
            return False

        # Create listener task
        listener_task = asyncio.create_task(listen_loop())
        
        # Give the listener a moment to connect
        await asyncio.sleep(1)

        # Send the message
        print(f"📤 Sending message...")
        await client.session.chat(
            id=session_id,
            parts=[{"type": "text", "text": message}],
            provider_id=OPENCODE_DEFAULT_PROVIDER,
            model_id=OPENCODE_DEFAULT_MODEL
        )
        print("✅ Message sent!")
        
        # Wait for listener to finish (idle status) or timeout
        try:
            async with asyncio.timeout(timeout):
                await listener_task
                print("\n✅ Task completed (idle status)!")
                return True
        except asyncio.TimeoutError:
            print(f"\n⏰ Timeout waiting for completion! Checking messages directly...")
            listener_task.cancel()
            await async_get_messages(session_id)
            return False
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False
    finally:
        await client.close()


async def async_delete_session(session_id: str):
    """Delete a session (async)"""
    print_header(f"Delete Session: {session_id}")
    
    client = AsyncOpencode(
        base_url=OPENCODE_BASE_URL,
        default_headers=get_auth_headers() or None,
    )
    
    try:
        await client.session.delete(id=session_id)
        print(f"✅ Session {session_id} deleted")
    except opencode_ai.NotFoundError:
        print(f"⚠️ Session not found: {session_id}")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        await client.close()


# =============================================================================
# Complete Workflow Example
# =============================================================================

async def complete_workflow_example():
    """
    Complete workflow demonstrating:
    1. Health check
    2. Create session
    3. Send message
    4. Stream response
    5. Get messages
    6. Delete session
    """
    print_header("🚀 COMPLETE WORKFLOW EXAMPLE")
    
    # 1. Health check
    await async_health_check()
    
    # 2. Create session
    session_id = await async_create_session()
    if not session_id:
        print("❌ Failed to create session, exiting...")
        return
    
    try:
        # 3. Send message and wait for response
        message = "Say hello and tell me what you can help with in 2 sentences."
        success = await async_send_and_wait(session_id, message, timeout=180.0)
        
        if success:
            # 4. Get all messages in session
            await async_get_messages(session_id)
        
    finally:
        # 5. Clean up - delete session
        await async_delete_session(session_id)
    
    print_header("✅ WORKFLOW COMPLETE")


# =============================================================================
# Interactive Menu
# =============================================================================

async def interactive_menu():
    """Interactive menu for testing OpenCode operations"""
    print_header("🤖 OpenCode Interactive Client")
    print(f"Server: {OPENCODE_BASE_URL}")
    
    current_session: Optional[str] = None
    
    while True:
        print("\n" + "-" * 40)
        print("Options:")
        print("  1. Health check")
        print("  2. List sessions")
        print("  3. Create new session")
        print("  4. Send message (requires session)")
        print("  5. Stream events (requires session)")
        print("  6. Get messages (requires session)")
        print("  7. Abort session (requires session)")
        print("  8. Delete session (requires session)")
        print("  9. Run complete workflow example")
        print("  0. Exit")
        
        if current_session:
            print(f"\n📌 Current session: {current_session}")
        
        try:
            choice = input("\nEnter choice: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\n👋 Goodbye!")
            break
        
        if choice == "0":
            print("\n👋 Goodbye!")
            break
            
        elif choice == "1":
            await async_health_check()
            
        elif choice == "2":
            sync_list_sessions()
            
        elif choice == "3":
            session_id = await async_create_session()
            if session_id:
                current_session = session_id
                print(f"📌 Current session set to: {current_session}")
                
        elif choice == "4":
            if not current_session:
                print("⚠️ No session selected. Create one first (option 3)")
                continue
            
            try:
                message = input("Enter message: ").strip()
                if message:
                    await async_send_and_wait(current_session, message, timeout=120.0)
            except (KeyboardInterrupt, EOFError):
                print("\n⏹️ Cancelled")
                
        elif choice == "5":
            if not current_session:
                print("⚠️ No session selected. Create one first (option 3)")
                continue
            await async_stream_events(current_session, timeout=30.0)
            
        elif choice == "6":
            if not current_session:
                print("⚠️ No session selected. Create one first (option 3)")
                continue
            await async_get_messages(current_session)
            
        elif choice == "7":
            if not current_session:
                print("⚠️ No session selected. Create one first (option 3)")
                continue
            await async_abort_session(current_session)
            
        elif choice == "8":
            if not current_session:
                print("⚠️ No session selected. Create one first (option 3)")
                continue
            await async_delete_session(current_session)
            current_session = None
            
        elif choice == "9":
            await complete_workflow_example()
            
        else:
            print("⚠️ Invalid choice")


# =============================================================================
# Main Entry Point
# =============================================================================

def main():
    """Main entry point"""
    print("""
╔═══════════════════════════════════════════════════════════════╗
║           OpenCode Server - Python SDK Demo                   ║
╠═══════════════════════════════════════════════════════════════╣
║  Make sure OpenCode server is running:                        ║
║    $ opencode serve                                           ║
║                                                               ║
║  Or with Docker:                                              ║
║    $ docker-compose up opencode-server -d                     ║
╚═══════════════════════════════════════════════════════════════╝
    """)
    
    # Check command line arguments
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "health":
            sync_health_check()
            
        elif command == "sessions":
            sync_list_sessions()
            
        elif command == "create":
            sync_create_session()
            
        elif command == "workflow":
            asyncio.run(complete_workflow_example())
            
        elif command == "interactive":
            asyncio.run(interactive_menu())
            
        else:
            print(f"Unknown command: {command}")
            print("\nAvailable commands:")
            print("  health      - Check server health")
            print("  sessions    - List all sessions")
            print("  create      - Create new session")
            print("  workflow    - Run complete workflow example")
            print("  interactive - Start interactive menu")
    else:
        # Default: run interactive menu
        asyncio.run(interactive_menu())


if __name__ == "__main__":
    main()