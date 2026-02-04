import logging
import uuid
import asyncio
import httpx
import os
import json
from datetime import datetime
from typing import Dict, Any, Optional, List, Callable, AsyncGenerator

from app.models.messages import Message
from app.core.config import settings
from app.services.security_service import security_service

logger = logging.getLogger(__name__)
TAG = "[OpenCode]"

class OpenCodeExecutionMixin:
    """Mixin for OpenCode execution logic."""

    async def execute_with_streaming(
        self,
        instruction: str,
        project_path: str,
        session_id: Optional[str] = None,  # Database session record ID
        log_callback: Optional[Callable[[str], Any]] = None,
        images: Optional[List[Dict[str, Any]]] = None,
        model: Optional[str] = None,
        is_initial_prompt: bool = False,
        use_system_prompt: bool = True,
        db: Optional[Any] = None,  # Database session for persistence
    ) -> AsyncGenerator[Message, None]:
        """Execute instruction with OpenCode and stream responses via event stream."""
        # Generate session_id if not provided (match ClaudeCode pattern)
        if session_id is None:
            session_id = f"opencode-{uuid.uuid4().hex[:8]}"
            logger.info(f"{TAG} Generated session_id: {session_id}")


        logger.info(f"{TAG} Starting execution for session {session_id}")

        try:
            client = self._get_client(working_directory=project_path)
            base_url = getattr(client.client, '_base_url', settings.opencode_base_url)

            system_prompt = await self._load_system_prompt(project_path) if use_system_prompt else ""

            # Get project_id from project_path
            project_id = os.path.basename(project_path)

            # Session Management: Get existing or create new
            opencode_session_id, working_dir = await self._resolve_session(
                client=client,
                project_id=project_id,
                project_path=project_path,
                db_session_id=session_id,
                db=db
            )
            
            # Store mapping for cancellation
            if session_id:
                self.session_id_mapping[session_id] = opencode_session_id
                self.working_dir_mapping[session_id] = working_dir
                logger.debug(f"{TAG} Stored session mapping: {session_id} -> {opencode_session_id}, workdir={working_dir}")
            
            message_content = await self._prepare_message_content(instruction, project_path, is_initial_prompt)
            provider_id, model_id = self._parse_model_config(model)

            logger.info(f"{TAG} Using model: {provider_id}/{model_id}")
            event_stream = client.subscribe_events_async(directory=working_dir)

            # Send message task
            message_task = asyncio.create_task(
                self._send_message_async(base_url, opencode_session_id, working_dir, message_content, provider_id, model_id, system_prompt, images=images)
            )

            try:
                # Track active client for cancellation (match ClaudeCode pattern)
                if session_id:
                    self.active_clients[session_id] = client
                    logger.debug(f"{TAG} Tracking client for session {session_id}")
                
                logger.info(f"{TAG} 🔄 Starting event stream loop for session {session_id}")
                async for message in self._process_event_stream(event_stream, opencode_session_id, session_id, model, project_path,base_url, working_dir, provider_id, model_id, system_prompt  ):
                    # Check for cancellation (match ClaudeCode pattern)
                    if session_id and self.cancel_flags.get(session_id, False):
                        logger.info(f"{TAG} 🛑 Cancellation detected for session {session_id}, raising cancellation")
                        logger.debug(f"{TAG} Cancel flag state: {self.cancel_flags.get(session_id)}")
                        # Clean up cancel flag
                        self.cancel_flags.pop(session_id, None)
                        raise asyncio.CancelledError(f"Session {session_id} was cancelled by user")
                    
                    yield message
                        
            except (asyncio.TimeoutError, httpx.ReadTimeout, httpx.ConnectTimeout) as e:
                # Abort server-side operations on timeout
                try:
                    working_dir = self.working_dir_mapping.get(session_id)
                    logger.warning(f"{TAG} Timeout detected, aborting session {opencode_session_id}")
                    await self._abort_session_async(base_url, opencode_session_id, working_dir)
                except Exception as abort_err:
                    logger.error(f"{TAG} Failed to abort session on timeout: {abort_err}")
                
                # Cancel message task
                if not message_task.done():
                    message_task.cancel()
                    try:
                        await message_task
                    except asyncio.CancelledError:
                        pass
                
                error_msg = "The AI assistant took too long to respond. Please try a simpler request or try again."
                logger.error(f"{TAG} {error_msg}")
                yield Message(
                    id=str(uuid.uuid4()),
                    project_id=project_path,
                    role="assistant",
                    message_type="error",
                    content=error_msg,
                    metadata_json={"error": error_msg, "session_id": session_id},
                    session_id=session_id,
                    created_at=datetime.utcnow()
                )

            # Wait for message task to complete (if not cancelled)
            if not message_task.done():
                await message_task

        except Exception as e:
            import traceback
            error_traceback = traceback.format_exc()

            logger.error(f"{TAG} Execution failed: {e}")
            logger.error(f"{TAG} Full traceback:\n{error_traceback}")
            logger.error(f"{TAG} Context - session_id: {session_id}, project_path: {project_path}")

            # Categorize the error for better user messaging
            error_str = str(e).lower()
            error_type = type(e).__name__

            if "timeout" in error_str:
                user_message = "The AI assistant took too long to respond. Please try a simpler request or try again."
                error_category = "TIMEOUT"
            elif "connection" in error_str or "network" in error_str:
                user_message = "Lost connection to the AI assistant. Please check your network and try again."
                error_category = "CONNECTION"
            elif "permission" in error_str or "access" in error_str:
                user_message = "The AI assistant doesn't have permission to access required files."
                error_category = "PERMISSION"
            elif "file" in error_str or "directory" in error_str:
                user_message = "The AI assistant couldn't access required files or directories."
                error_category = "FILE_SYSTEM"
            elif "session" in error_str:
                user_message = "AI assistant session expired. Please start a new conversation."
                error_category = "SESSION"
            else:
                user_message = "The AI assistant encountered an error while processing your request."
                error_category = "EXECUTION"

            yield Message(
                id=str(uuid.uuid4()),
                project_id=project_path,
                role="assistant",
                message_type="error",
                content=user_message,
                metadata_json={
                    "error": str(e),
                    "error_category": error_category,
                    "error_type": error_type,
                    "session_id": session_id,
                    "retry_possible": error_category in ["TIMEOUT", "CONNECTION", "EXECUTION"]
                },
            )
            
        finally:
            # Abort server session if still running (ensures cleanup on any exit)
            if session_id in self.active_clients:
                try:
                    working_dir = self.working_dir_mapping.get(session_id)
                    logger.info(f"{TAG} Cleanup: Aborting session {opencode_session_id if 'opencode_session_id' in locals() else 'unknown'}")
                    if 'opencode_session_id' in locals() and 'base_url' in locals():
                        await self._abort_session_async(base_url, opencode_session_id, working_dir)
                except Exception as e:
                    logger.warning(f"{TAG} Failed to abort session during cleanup: {e}")
            
            # Cleanup tracking (match ClaudeCode pattern)
            if session_id:
                self.active_clients.pop(session_id, None)
                self.cancel_flags.pop(session_id, None)
                self.session_id_mapping.pop(session_id, None)
                self.working_dir_mapping.pop(session_id, None)
                logger.debug(f"{TAG} Cleaned up tracking for session {session_id}")

    async def _load_system_prompt(self, project_path: str) -> str:
        """Load system prompt for the session."""
        try:
            # Use existing claude_act prompt loading with CLI type
            from app.services.claude_act import get_system_prompt
            system_prompt = get_system_prompt(cli_type="opencode")
            
            # [NEW] LAYER 3: Sandwich Defense
            # Wraps system prompt with security instructions if enabled
            system_prompt = security_service.create_defense_prompt(system_prompt)
            
            logger.info(f"{TAG} System prompt loaded: {len(system_prompt)} chars")
            return system_prompt

        except Exception as e:
            import traceback
            logger.error(f"{TAG} Failed to load system prompt: {e}")
            logger.error(f"{TAG} System prompt traceback:\n{traceback.format_exc()}")
            logger.warning(f"{TAG} Using default system prompt as fallback")
            return "You are an AI coding assistant. Help the user with their coding tasks."

    async def _prepare_message_content(self, instruction: str, project_path: str, is_initial_prompt: bool) -> str:
        """Prepare message content with prompts and project context."""
        message_content = instruction
        # Add project structure info for initial prompts
        if is_initial_prompt:
            try:
                # _get_project_structure is in OpenCodeUtilsMixin
                project_info = self._get_project_structure(project_path)
                if project_info and len(project_info) < 5000:
                    message_content = f"{project_info}\n\n{message_content}"
                elif project_info:
                    logger.warning(f"{TAG} Project structure too large, skipping")

            except Exception as e:
                logger.warning(f"{TAG} Failed to get project structure: {e}")

            # add instructions skill
            # message_content = message_content + "\n## Note system: If the user's question falls into one of the five categories above, they must follow the instructions and read the skill file appropriate to the question."

        return message_content

    def _parse_model_config(self, model: Optional[str] = None) -> tuple[str, str]:
        """Parse model configuration into provider and model IDs."""
        # Priority 1: Provided model parameter (from payload)
        logger.info(f"{TAG} Model: {model}")
        if model and "/" in model:
            return model.split("/", 1)
        
        # Priority 2: Environment variables (.env)
        if settings.opencode_provider_id and settings.opencode_model_id:
            return settings.opencode_provider_id, settings.opencode_model_id
        
        # Priority 3: Hardcoded Default
        return "zai-coding-plan", "glm-4.6"
    
    async def _send_message_async(
        self,
        base_url: str,
        session_id: str,
        working_dir: str,
        message_content: str,
        provider_id: str,
        model_id: str,
        system_prompt: str = None,
        delay: float = 0.1,
        images: Optional[List[Dict[str, Any]]] = None
    ) -> None:
        try:
            logger.info(f"{TAG} 📤 Sending message to session {session_id}")
            logger.info(f"{TAG} 🤖 Model: {provider_id}/{model_id}")
            await asyncio.sleep(delay)
            
            # Build message parts starting with text
            message_parts = [{"type": "text", "text": message_content}]
            
            # Add image parts if provided
            logger.info(f"{TAG} 📎 Images parameter: {len(images) if images else 0} items")
            if images:
                logger.info(f"{TAG} 🖼️ Adding {len(images)} image(s) to message")
                for img in images:
                    # Support both dict and Pydantic ImageAttachment objects
                    if hasattr(img, 'model_dump'):
                        # Pydantic model - convert to dict
                        img = img.model_dump()
                    elif hasattr(img, '__dict__') and not isinstance(img, dict):
                        # Plain object - use __dict__
                        img = vars(img)
                    
                    # Now img is definitely a dict
                    mime = img.get("mime_type", "image/jpeg")
                    image_url = None
                    
                    # Priority 1: If base64 data is provided, wrap it in a data URL
                    base64_data = img.get("base64_data")
                    if base64_data:
                        image_url = f"data:{mime};base64,{base64_data}"
                        logger.debug(f"{TAG} Using base64 data for image")
                    else:
                        # Priority 2: Try to read from local file path (like Gemini CLI)
                        local_path = img.get("path") or img.get("url")
                        if local_path and os.path.exists(local_path):
                            try:
                                import base64 as b64
                                with open(local_path, "rb") as f:
                                    file_data = f.read()
                                file_base64 = b64.b64encode(file_data).decode("utf-8")
                                image_url = f"data:{mime};base64,{file_base64}"
                                logger.info(f"{TAG} 📂 Read image from local path: {local_path}")
                            except Exception as read_err:
                                logger.warning(f"{TAG} Failed to read file {local_path}: {read_err}")
                                image_url = local_path  # Fallback to using path as URL
                        elif local_path:
                            # File doesn't exist locally, use as URL
                            image_url = local_path
                            logger.debug(f"{TAG} Using path as URL: {local_path[:50]}...")
                    
                    if image_url:
                        message_parts.append({
                            "type": "file",
                            "mime": mime,
                            "filename": img.get("name") or img.get("filename"),
                            "url": image_url
                        })
            
            # Disable internal timeout to prevent interruption during inference
            async with httpx.AsyncClient(timeout=httpx.Timeout(9999, read=None)) as http_client:
                message_body = {
                    "parts": message_parts,
                    "model": {
                        "providerID": provider_id,
                        "modelID": model_id
                    }
                }

                if system_prompt:
                    message_body["system"] = system_prompt
                    
                params = {"directory": working_dir}
                
                # Log payload details
                text_parts = [p for p in message_parts if p.get("type") == "text"]
                file_parts = [p for p in message_parts if p.get("type") == "file"]
                logger.info(f"{TAG} 📤 Payload: {len(text_parts)} text part(s), {len(file_parts)} file part(s)")
                for fp in file_parts:
                    url_preview = str(fp.get("url", ""))[:50] + "..." if len(str(fp.get("url", ""))) > 50 else fp.get("url", "")
                    logger.info(f"{TAG}    📎 File: {fp.get('filename')} ({fp.get('mime')}) - {url_preview}")
                
                logger.info(f"{TAG} Sending to: {base_url}/session/{session_id}/message")
                response = await http_client.post(
                    f"{base_url}/session/{session_id}/message",
                    json=message_body,
                    params=params
                )
                if response.status_code == 200:
                    logger.info(f"{TAG} ✅ Message sent successfully")
                    # logger.debug(f"{TAG} Message response: {response.json()}")
                else:
                    logger.error(f"{TAG} ❌ Message send failed: {response.status_code}")

        except Exception as e:
            import traceback
            error_traceback = traceback.format_exc()

            logger.error(f"{TAG} ❌ Failed to send message: {e}")
            logger.error(f"{TAG} Full traceback:\n{error_traceback}")
            logger.error(f"{TAG} Context - session_id: {session_id}, base_url: {base_url}")