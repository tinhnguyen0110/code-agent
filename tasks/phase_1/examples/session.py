import logging
import os
import httpx
from typing import Dict, Any, Optional

from app.core.config import settings
from app.services.opencode_client_wrapper import OpenCodeClient

logger = logging.getLogger(__name__)
TAG = "[OpenCode]"

class OpenCodeSessionMixin:
    """Mixin for OpenCode session management and availability."""

    def _get_client(self, working_directory: Optional[str] = None) -> OpenCodeClient:
        """Get OpenCode client instance (creates new client each time)."""
        try:
            logger.debug(f"{TAG} Creating client for: {settings.opencode_base_url}")
            return OpenCodeClient(base_url=settings.opencode_base_url)
        except Exception as e:
            logger.error(f"{TAG} Failed to create client: {e}")
            raise

    async def cancel_session(self, session_id: str) -> bool:
        """Cancel an ongoing session."""
        try:
            logger.info(f"{TAG} 🛑 Cancelling session {session_id}")
            
            # self.session_id_mapping etc. will be available on the main class instance
            opencode_session_id = self.session_id_mapping.get(session_id)
            working_dir = self.working_dir_mapping.get(session_id)
            
            if not opencode_session_id:
                logger.warning(f"{TAG} Session ID not found for {session_id}")
                self.cancel_flags[session_id] = True
                return False
            
            self.cancel_flags[session_id] = True
            base_url = settings.opencode_base_url
            abort_success = await self._abort_session_async(base_url, opencode_session_id, working_dir)
            
            self._close_event_stream(session_id)
            
            if abort_success:
                logger.info(f"{TAG} ✅ Session cancelled successfully")
            else:
                logger.warning(f"{TAG} ⚠️ Abort may have failed")
            
            return abort_success
            
        except Exception as e:
            logger.error(f"{TAG} ❌ Error cancelling session {session_id}: {e}")
            self.cancel_flags[session_id] = True
            return False

    async def _abort_session_async(
        self,
        base_url: str,
        opencode_session_id: str,
        working_dir: Optional[str] = None
    ) -> bool:
        """Abort/cancel ongoing session operations on the OpenCode server."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as http_client:
                abort_url = f"{base_url}/session/{opencode_session_id}/abort"
                params = {"directory": working_dir} if working_dir else {}
                
                logger.debug(f"{TAG} Aborting: POST {abort_url}")
                response = await http_client.post(abort_url, params=params)
                
                if response.status_code == 200:
                    return True
                else:
                    logger.warning(f"{TAG} Abort failed: HTTP {response.status_code}")
                    return False
                    
        except httpx.TimeoutException:
            logger.error(f"{TAG} ⚠️ Abort request timed out for session {opencode_session_id}")
            return False
        except Exception as e:
            logger.error(f"{TAG} ⚠️ Failed to abort session {opencode_session_id}: {e}")
            return False

    def _close_event_stream(self, session_id: str):
        """Force close the event stream for a session to unblock waiting."""
        try:
            client = self.active_clients.get(session_id)
            if client and hasattr(client, 'client'):
                if hasattr(client.client, '_client') and client.client._client:
                    logger.info(f"{TAG} 🔌 Closing HTTP connection for session {session_id}")
                    try:
                        import asyncio
                        asyncio.create_task(client.client._client.aclose())
                    except:
                        pass
                else:
                    logger.debug(f"{TAG} No HTTP client to close for session {session_id}")
        except Exception as e:
            logger.debug(f"{TAG} Error closing event stream: {e}")

    async def check_availability(self) -> Dict[str, Any]:
        """Check if OpenCode server is available and configured."""
        try:
            base_url = settings.opencode_base_url
            
            try:
                check_url = f"{base_url.rstrip('/')}/global/health"
                logger.info(f"{TAG} check health with endpoint: " + check_url)
                
                # Use self.opencode_connect_timeout if available, else default
                timeout = getattr(self, 'opencode_connect_timeout', 30.0)
                
                async with httpx.AsyncClient(timeout=timeout) as client:
                    response = await client.get(check_url)
                    server_reachable = response.status_code == 200
                    status_code = response.status_code
                    
                    version = None
                    if server_reachable:
                        try:
                            health_data = response.json()
                            version = health_data.get("version")
                        except:
                            pass
                        
            except httpx.RequestError as e:
                logger.error(f"{TAG} RequestError connecting to health endpoint: {e}")
                server_reachable = False
                status_code = None
                version = None
            except Exception as e:
                logger.error(f"{TAG} Unexpected error connecting to health endpoint: {e}")
                server_reachable = False
                status_code = None
                version = None
            
            if server_reachable:
                status_msg = f"OpenCode server is healthy (v{version})" if version else f"OpenCode server is healthy (HTTP {status_code})"
                logger.debug(f"{TAG} {status_msg}")
                return {
                    "available": True,
                    "configured": True,
                    "status": status_msg,
                    "base_url": base_url,
                    "version": version,
                    "models": self.get_supported_models() if hasattr(self, 'get_supported_models') else [], # Defensive call
                    "default_models": [f"{settings.opencode_provider_id}/{settings.opencode_model_id}"]
                }
            else:
                logger.error(f"{TAG} Cannot connect to server at {base_url}")
                return {
                    "available": False,
                    "configured": True,
                    "error": "Cannot connect to OpenCode server",
                    "status": "OpenCode server is not reachable",
                    "base_url": base_url
                }
                
        except Exception as e:
            logger.error(f"{TAG} Availability check failed: {e}")
            return {
                "available": False,
                "configured": False,
                "error": f"OpenCode server not available: {e}",
                "status": "OpenCode server is not running or not accessible"
            }

    async def _resolve_session(
        self,
        client: OpenCodeClient,
        project_id: str,
        project_path: str,
        db_session_id: str,
        db: Optional[Any] = None
    ) -> tuple[str, str]:
        """Resolve session ID: get from DB, verify, or create new."""
        # Transform path for OpenCode container
        # Expect _transform_path_for_opencode to be available via mixin composition
        working_dir_for_opencode = self._transform_path_for_opencode(project_path)

        # Step 1: Try to load existing session from database
        opencode_session_id = await self.get_session_id(project_id, db) if db else None

        if opencode_session_id:
            # Step 2: Verify that the session still exists in OpenCode server
            session_exists = await self._verify_session_exists(client, opencode_session_id, working_dir_for_opencode)

            if session_exists:
                logger.info(f"{TAG} ✅ Resuming existing session: {opencode_session_id}")
                return opencode_session_id, working_dir_for_opencode
            else:
                logger.warning(
                    f"{TAG} ⚠️  Session {opencode_session_id} not found in OpenCode server, "
                    f"creating new session"
                )
                opencode_session_id = None

        # Step 3: Create new OpenCode session if needed
        if not opencode_session_id:
            opencode_session_id = await self._get_or_create_session(
                client, db_session_id, project_path, working_dir_for_opencode
            )

            # Step 4: Save the new session to database
            if opencode_session_id and db:
                await self.set_session_id(project_id, opencode_session_id, db_session_id, db)
                logger.info(f"{TAG} 💾 Saved new session to database: {opencode_session_id}")

        return opencode_session_id, working_dir_for_opencode

    async def _get_or_create_session(
        self,
        client,
        database_session_id: str,
        project_path: str,
        working_dir_for_opencode: str
    ) -> str:
        """Create OpenCode session."""
        try:
            # Ensure directory exists using the ORIGINAL path (for host filesystem)
            os.makedirs(project_path, exist_ok=True)
            logger.info(f"{TAG} Ensured directory exists: {project_path}")
            logger.info(f"{TAG} Using OpenCode workspace: {working_dir_for_opencode}")

            session_data = {
                "title": f"OpenCode-Session-{database_session_id}"
            }

            # Use transformed path for OpenCode API call
            params = {"directory": working_dir_for_opencode}

            async with httpx.AsyncClient(timeout=self.opencode_session_timeout) as http_client:
                logger.info(f"{TAG} posting url: {client.client._base_url}/session")
                response = await http_client.post(
                    f"{client.client._base_url}/session",
                    json=session_data,
                    params=params
                )

                if response.status_code == 200:
                    session_result = response.json()
                    opencode_session_id = session_result.get("id")

                    if opencode_session_id:
                        logger.info(f"{TAG} ✅ Session created: {opencode_session_id}")
                        logger.debug(response.json())
                        return opencode_session_id
                    else:
                        logger.error(f"{TAG} Session creation failed - no ID in response: {session_result}")
                        return None
                else:
                    logger.error(f"{TAG} Session creation failed: {response.status_code} - {response.text}")
                    return None
        except Exception as e:
            import traceback
            logger.error(f"{TAG} Session creation failed: {e}")
            logger.error(f"{TAG} Session traceback:\n{traceback.format_exc()}")
            return None

    async def _verify_session_exists(
        self,
        client: OpenCodeClient,
        opencode_session_id: str,
        working_dir: str
    ) -> bool:
        """Verify that a session still exists in OpenCode server."""
        try:
            base_url = getattr(client.client, '_base_url', settings.opencode_base_url)
            verification_timeout = 10.0

            async with httpx.AsyncClient(timeout=verification_timeout) as http_client:
                # Try to get session info
                response = await http_client.get(
                    f"{base_url}/session/{opencode_session_id}",
                    params={"directory": working_dir}
                )

                if response.status_code == 200:
                    logger.debug(f"{TAG} Session {opencode_session_id} exists and is valid")
                    return True
                elif response.status_code == 404:
                    logger.warning(f"{TAG} Session {opencode_session_id} not found (404)")
                    return False
                else:
                    logger.warning(f"{TAG} Session check returned {response.status_code}, assuming invalid")
                    return False

        except httpx.TimeoutException:
            logger.warning(f"{TAG} Timeout checking session {opencode_session_id}, assuming invalid")
            return False
        except Exception as e:
            logger.error(f"{TAG} Error verifying session {opencode_session_id}: {e}")
            return False

    async def get_session_id(self, project_id: str, db: Optional[Any] = None) -> Optional[str]:
        """Get latest OpenCode session ID for project from database."""
        if db:
            try:
                from app.models.sessions import Session as SessionModel
                from sqlalchemy import desc

                # Get latest OpenCode session for this project (completed or active, excluding failed)
                latest_session = db.query(SessionModel).filter(
                    SessionModel.project_id == project_id,
                    SessionModel.cli_type == "opencode",
                    SessionModel.status.in_(["active", "completed"]),
                    SessionModel.cli_session_id.isnot(None)
                ).order_by(
                    desc(SessionModel.started_at)
                ).first()

                if latest_session and latest_session.cli_session_id:
                    logger.info(f"{TAG} Resuming session from DB: {latest_session.cli_session_id}")
                    return latest_session.cli_session_id
                else:
                    logger.info(f"{TAG} No active session found in DB for project {project_id}")
                    return None

            except Exception as e:
                logger.error(f"{TAG} Failed to get session ID from DB: {e}")
                return None

        # No database session provided
        return None

    async def set_session_id(
        self,
        project_id: str,
        opencode_session_id: str,
        db_session_id: Optional[str] = None,
        db: Optional[Any] = None
    ) -> None:
        """Save OpenCode session ID to database."""
        if db and db_session_id:
            try:
                from app.models.sessions import Session as SessionModel

                # Update the session record with OpenCode session ID
                session_record = db.query(SessionModel).filter(
                    SessionModel.id == db_session_id
                ).first()

                if session_record:
                    session_record.cli_session_id = opencode_session_id
                    db.commit()
                    logger.info(
                        f"{TAG} Saved session ID to DB: {opencode_session_id} "
                        f"(project: {project_id}, record: {db_session_id})"
                    )
                else:
                    logger.warning(f"{TAG} Session record not found: {db_session_id}")

            except Exception as e:
                logger.error(f"{TAG} Failed to save session ID to DB: {e}")
                if db:
                    db.rollback()
        else:
            logger.debug(f"{TAG} No database session provided, skipping persistence")