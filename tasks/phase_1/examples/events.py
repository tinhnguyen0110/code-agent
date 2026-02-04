import logging
import json
import uuid
import asyncio
import httpx
from datetime import datetime
from typing import Dict, Any, Optional, AsyncGenerator

from app.models.messages import Message
from app.core.config import settings

logger = logging.getLogger(__name__)
TAG = "[OpenCode]"

class OpenCodeEventsMixin:
    """Mixin for OpenCode event handling and formatting."""

    async def _process_event_stream(
        self,
        event_stream,
        opencode_session_id: str,
        session_id: str,
        model: Optional[str],
        project_path: str,
        base_url: str,
        working_dir: str,
        provider_id: str,
        model_id: str,
        system_prompt: str
    ) -> AsyncGenerator[Message, None]:
        """Process events from OpenCode event stream."""
        event_count = 0
        session_completed = False
        last_info_sent = None
        accumulated_text = ""
        accumulated_reasoning = ""
        current_message_id = None
        permission_flag = False
        
        # Track message costs for total calculation
        message_costs = {}  # messageID -> latest cost
        
        # Track session hierarchy and agent relationships
        session_hierarchy = {}  # child_session_id -> parent_session_id
        session_agents = {}     # session_id -> agent_name
        message_sessions = {}   # message_id -> session_id
        agent_costs = {}        # agent_name -> total_cost
        
        # Track token totals
        total_tokens = {
            "input_tokens": 0,
            "output_tokens": 0,
            "cache_creation_input_tokens": 0,
            "cache_read_input_tokens": 0
        }
        
        # Store main session info
        session_agents[opencode_session_id] = None  # Will be set when we see first message
        
        # Deduplication tracking
        seen_hierarchies = set()  # Track logged session hierarchy pairs
        last_message_log = None   # Track last message.updated log to avoid duplicates
        
        logger.info(f"{TAG} 📡 Event stream starting for opencode_session={opencode_session_id}, db_session={session_id}")
        
        async for event in event_stream:
            try:
                event_count += 1
                
                # CRITICAL: Check cancel flag INSIDE event loop
                if session_id and self.cancel_flags.get(session_id, False):
                    logger.info(f"{TAG} 🛑 Cancellation detected, stopping event stream")
                    break  # Exit the event stream loop immediately
                
                if not isinstance(event, dict):
                    logger.warning(f"{TAG} Event #{event_count}: Not a dict, type={type(event)}")
                    continue
                   
                
                event_type = event.get('type', 'unknown')
                properties = event.get('properties', {})
                
                event_session_id = self._extract_session_id_from_properties(properties)
                
                # if event_session_id and event_session_id != opencode_session_id:
                #     # logger.warning(f"{TAG} Skipping event for different session: {event_session_id}")
                #     continue
                
                if event_type == "permission.updated":
                    # pass
                    logger.debug(f"{TAG} Event #{event_count}: type={event_type}; event_id={event_session_id} - full event: {event}")
                elif event_type == "message.part.updated":
                    part = properties.get('part', {})
                    if part.get('type') == "tool":
                        tool_result = self._handle_tool_part(part)
                        if tool_result:
                            tool_name = part.get('tool', 'unknown')
                            status = part.get('state', {}).get('status', 'unknown')
                            # Only log completed/error tools, skip running/pending for brevity
                            if status in ['completed', 'error']:
                                logger.debug(
                                    f"{TAG} Event #{event_count}: Tool '{tool_name}' {status} in session {event_session_id}"
                                )
                    #skip type message.part.updated for less verbose logging
                elif event_type == "message.updated":
                    formatted_msg = self._format_message_updated_event(event)
                    if formatted_msg:
                        # Deduplicate: only log if different from last message
                        if formatted_msg != last_message_log:
                            # Check if this is a subagent message
                            info = properties.get('info', {})
                            msg_session_id = info.get('sessionID')
                            is_subagent = msg_session_id != opencode_session_id
                            prefix = "[SUBAGENT]" if is_subagent else "[MAIN]   "
                            
                            logger.debug(
                                f"{TAG} {prefix} Event #{event_count}: {formatted_msg}"
                            )
                            last_message_log = formatted_msg
                else:
                    # Process session events for hierarchy tracking
                    if event_type in ["session.created", "session.updated"]:
                        info = properties.get('info', {})
                        sess_id = info.get('id')
                        parent_sess_id = info.get('parentID')
                        
                        if sess_id and parent_sess_id:
                            session_hierarchy[sess_id] = parent_sess_id
                            
                            # Deduplicate: only log once per hierarchy pair
                            hierarchy_key = f"{sess_id}->{parent_sess_id}"
                            if hierarchy_key not in seen_hierarchies:
                                seen_hierarchies.add(hierarchy_key)
                                logger.info(f"{TAG} 🔗 Subagent session detected: {sess_id[:20]}... (parent: {parent_sess_id[:20]}...)")
                        continue
                    
                    if event_type in ["session.status", "server.heartbeat", "session.diff"]:
                        continue
                    # logger.debug(f"{TAG} Processing event #{event_count}: type={event_type}, event_id={event_session_id} , properties_keys={list(properties.keys())}, {event}")
                # Streaming Content Events (text, reasoning, tool events)
                
                if event_type == 'message.part.updated':
                    part = properties.get('part', {})
                    delta = properties.get('delta')
                    
                    if part:
                        part_id = part.get('id')
                        part_msg_id = part.get('messageID') or properties.get('messageID')
                        part_call_id = part.get('callID')

                        if part.get('type') == "text" and not part.get('synthetic', False):
                            # Only process if we have actual delta content
                            if delta:
                                accumulated_text += delta
                        
                        elif part.get('type') == "reasoning":
                            # Yield reasoning content
                            if delta:
                                accumulated_reasoning += delta

                        elif part.get('type') == "tool":
                            
                            # Use the tool handler method
                            tool_result = self._handle_tool_part(part)

                            if tool_result:
                                # print(event)
                                # Yield accumulated reasoning message if present
                                accumulated_reasoning = self.trim_newlines(accumulated_reasoning).strip()
                                if accumulated_reasoning:
                                    is_subagent_event = event_session_id != opencode_session_id
                                    yield Message(
                                        id=str(uuid.uuid4()),
                                        project_id=project_path,
                                        role="assistant",
                                        message_type="thinking",
                                        content=accumulated_reasoning,
                                        metadata_json={
                                            "session_id": session_id,
                                            "message_id": part_msg_id,
                                            "part_id": part_id,
                                            "cli_type": self.cli_type.value,
                                            "event_index": event_count,
                                            "hidden_from_ui": True  # Always hide reasoning, but logic is consistent
                                        },
                                        session_id=session_id,
                                        created_at=datetime.utcnow()
                                    )
                                    accumulated_reasoning = ""  # Reset after yielding

                                # Yield accumulated text message BEFORE tool if present
                                accumulated_text = self.trim_newlines(accumulated_text).strip()
                                if accumulated_text:
                                    is_subagent_event = event_session_id != opencode_session_id
                                    yield Message(
                                        id=str(uuid.uuid4()),
                                        project_id=project_path,
                                        role="assistant",
                                        message_type="chat",
                                        content=accumulated_text,
                                        metadata_json={
                                            "session_id": session_id,
                                            "message_id": part_msg_id,
                                            "part_id": part_id,
                                            "cli_type": self.cli_type.value,
                                            "event_index": event_count,
                                            "hidden_from_ui": is_subagent_event
                                        },
                                        session_id=session_id,
                                        created_at=datetime.utcnow()
                                    )
                                    accumulated_text = ""  # Reset after yielding


                                content = tool_result.get("text", "")
                                tool_name = tool_result.get("tool_name", "unknown")
                                status = tool_result.get("status", "unknown")
                                input_data = tool_result.get("input", "")
                                output = tool_result.get("output", "")
                                tool_title = tool_result.get("title", tool_name)
                                tool_call_id = tool_result.get("call_id") or part_call_id  # Use tool_result call_id as primary
                                
                                # Debug: trace call_id for correlation
                                logger.debug(f"{TAG} Tool {tool_name} status={status} call_id={tool_call_id} part_id={part_id}")
                                
                                # Create formatted tool summary with concise details
                                tool_summary = self._create_tool_summary(tool_name, input_data or {}, status, full_details=False)
                                
                                is_subagent_event = event_session_id != opencode_session_id
                                yield Message(
                                    id=str(uuid.uuid4()),
                                    project_id=project_path,
                                    role="assistant",
                                    message_type="tool_use",
                                    content=tool_summary,
                                    session_id=session_id,
                                    metadata_json={
                                        "session_id": session_id,
                                        "message_id": part_msg_id,
                                        "part_id": part_id,
                                        "call_id": tool_call_id,
                                        "tool_title": tool_title,
                                        "tool_name": tool_name,
                                        "tool_status": status,
                                        "tool_input": input_data,
                                        "tool_output": output,
                                        "cli_type": self.cli_type.value,
                                        "hidden_from_ui": is_subagent_event
                                    },
                                    created_at=datetime.utcnow()
                                )


                        
                # Message Metadata Updates (LLM API call completion, token reporting)
                elif event_type == 'message.updated':
                    info = properties.get('info', {})
                    if info and info.get('role') == 'assistant':
                        info_data = self._extract_message_info(info)
                        info_json = json.dumps(info_data, sort_keys=True)

                        # Track message cost and relationships
                        message_id = info.get('id')
                        msg_session_id = info.get('sessionID')
                        agent_name = info.get('agent', 'unknown')
                        cost = info_data.get('cost', 0.0)
                        tokens = info_data.get('tokens', {})
                        
                        if message_id and info_data:
                            message_costs[message_id] = cost
                            message_sessions[message_id] = msg_session_id
                            session_agents[msg_session_id] = agent_name
                            
                            # Track total tokens (sum across all messages)
                            total_tokens["input_tokens"] += tokens.get('input', 0)
                            total_tokens["output_tokens"] += tokens.get('output', 0)
                            total_tokens["cache_creation_input_tokens"] += tokens.get('cache', {}).get('write', 0)
                            total_tokens["cache_read_input_tokens"] += tokens.get('cache', {}).get('read', 0)
                            
                            # Track cost by agent
                            if agent_name not in agent_costs:
                                agent_costs[agent_name] = 0.0
                            # Update to latest cost for this message's agent
                            # (Since message costs are cumulative per message, we track per-message then sum)
                            agent_costs[agent_name] = sum(
                                message_costs[mid] 
                                for mid, msid in message_sessions.items() 
                                if session_agents.get(msid) == agent_name
                            )

                        if info_data and info_json != last_info_sent:
                            last_info_sent = info_json
                            has_error = info.get('error') is not None

                            # Yield accumulated reasoning message if present
                            if accumulated_reasoning:
                                is_subagent_event = event_session_id != opencode_session_id
                                yield Message(
                                    id=str(uuid.uuid4()),
                                    project_id=project_path,
                                    role="assistant",
                                    message_type="thinking",
                                    content=accumulated_reasoning,
                                    metadata_json={
                                        "session_id": session_id,
                                        "message_id": message_id,
                                        "cli_type": self.cli_type.value,
                                        "event_index": event_count,
                                        "hidden_from_ui": True  # Always hide reasoning
                                    },
                                    session_id=session_id,
                                    created_at=datetime.utcnow()
                                )
                                accumulated_reasoning = ""  # Reset after yielding

                            # Yield accumulated text message if present
                            if accumulated_text:
                                is_subagent_event = event_session_id != opencode_session_id
                                yield Message(
                                    id=str(uuid.uuid4()),
                                    project_id=project_path,
                                    role="assistant",
                                    message_type="chat",
                                    content=accumulated_text,
                                    metadata_json={
                                        "session_id": session_id,
                                        "message_id": message_id,
                                        "cli_type": self.cli_type.value,
                                        "event_index": event_count,
                                        "hidden_from_ui": is_subagent_event
                                    },
                                    session_id=session_id,
                                    created_at=datetime.utcnow()
                                )
                                accumulated_text = ""  # Reset after yielding

                            # Extract token usage
                            token_usage = {
                                "input_tokens": info_data.get('tokens', {}).get('input', 0),
                                "output_tokens": info_data.get('tokens', {}).get('output', 0),
                                "cache_creation_input_tokens": 0,
                                "cache_read_input_tokens": 0,
                                "total_cost_usd": info_data.get('cost', 0.0)
                            }

                            yield Message(
                                id=str(uuid.uuid4()),
                                project_id=project_path,
                                role="system",
                                message_type="result",
                                content="Completed" if not has_error else f"Error: {info.get('error')}",
                                metadata_json={
                                    "session_id": session_id,
                                    "message_id": message_id,
                                    "token_usage": token_usage,
                                    "cost": info_data.get('cost'),
                                    "hidden_from_ui": True,
                                    "event_index": event_count,
                                    "cli_type": self.cli_type.value,
                                },
                                session_id=session_id,
                                created_at=datetime.utcnow()
                            )

                
                elif event_type == 'permission.asked':
                    # Priority 0: Handle permission request
                    logger.info(f"\n[PERMISSION REQUEST] {properties}")
                    
                    # Extract permission ID (Flat structure confirmed by user)
                    perm_id = properties.get('id')
                    
                    # Avoid re-approving known permissions
                    if perm_id and perm_id not in self.approved_permissions:
                        self.approved_permissions.add(perm_id)
                        logger.info(f"  [AUTO-HANDLING: {self.permission_response.upper()}] Permission ID: {perm_id}")
                        
                        # Manually call the API since it's missing from SDK
                        async with httpx.AsyncClient(timeout=30.0) as http_client:
                            # New SDK: POST /permission/{requestID}/reply
                            # Payload: { "reply": "once" | "always" | "reject", "message": "optional" }
                            try:
                                perm_url = f"{settings.opencode_base_url}/permission/{perm_id}/reply"
                                resp = await self.http_client.post(
                                    perm_url,
                                    json={
                                        "reply": self.permission_response,
                                        "message": self.permission_rejection_message
                                    },
                                    params={"directory": working_dir}
                                )
                                if resp.status_code == 200:
                                    logger.info(f"  ✅ Permission response '{self.permission_response}' sent successfully!")
                                    
                                else:
                                    logger.error(f"  ❌ Failed to respond: {resp.status_code} {resp.text}")
                                    self.approved_permissions.remove(perm_id) # Retry if failed?
                            except Exception as e:
                                logger.error(f"  ❌ Error handling permission: {e}")
                                self.approved_permissions.remove(perm_id)
                
                # Session Completion - ONLY this event ends the session
                elif event_type == 'session.idle' and event_session_id == opencode_session_id:
                    # Calculate total session cost
                    total_cost = sum(message_costs.values())
                    
                    logger.info(f"{TAG} Session idle event received - terminating stream")
                    logger.info(f"{TAG} ")
                    logger.info(f"{TAG} {'='*60}")
                    logger.info(f"{TAG} 💰 FINAL COST SUMMARY")
                    logger.info(f"{TAG} {'='*60}")
                    logger.info(f"{TAG} Total Session Cost: ${total_cost:.4f} USD")
                    logger.info(f"{TAG} Messages Processed: {len(message_costs)}")
                    logger.info(f"{TAG} {'─'*60}")
                    
                    # Display cost breakdown by agent
                    if agent_costs:
                        # Determine main agent (the one in the root session)
                        main_agent = session_agents.get(opencode_session_id, 'unknown')
                        
                        # Separate main agent from subagents
                        main_agent_cost = agent_costs.get(main_agent, 0.0)
                        subagent_costs = {k: v for k, v in agent_costs.items() if k != main_agent}
                        
                        logger.info(f"{TAG} Main Agent: {main_agent}")
                        if total_cost > 0:
                            logger.info(f"{TAG}   Cost: ${main_agent_cost:.4f} ({(main_agent_cost/total_cost*100):.1f}%)")
                        else:
                            logger.info(f"{TAG}   Cost: ${main_agent_cost:.4f} (0.0%)")
                        
                        if subagent_costs:
                            subagent_total = sum(subagent_costs.values())
                            logger.info(f"{TAG} ")
                            logger.info(f"{TAG} Subagents: {len(subagent_costs)} agent(s)")
                            if total_cost > 0:
                                logger.info(f"{TAG}   Total Cost: ${subagent_total:.4f} ({(subagent_total/total_cost*100):.1f}%)")
                            else:
                                logger.info(f"{TAG}   Total Cost: ${subagent_total:.4f} (0.0%)")
                                
                            logger.info(f"{TAG}   Breakdown:")
                            for agent, cost in sorted(subagent_costs.items(), key=lambda x: x[1], reverse=True):
                                if total_cost > 0:
                                    logger.info(f"{TAG}     • {agent}: ${cost:.4f} ({(cost/total_cost*100):.1f}%)")
                                else:
                                    logger.info(f"{TAG}     • {agent}: ${cost:.4f} (0.0%)")
                        else:
                            logger.info(f"{TAG} ")
                            logger.info(f"{TAG} Subagents: None used")
                        
                        logger.info(f"{TAG} {'='*60}")
                    else:
                        logger.info(f"{TAG} {'='*60}")
                    
                    # Yield accumulated reasoning message if present
                    if accumulated_reasoning:
                        is_subagent_event = event_session_id != opencode_session_id
                        yield Message(
                            id=str(uuid.uuid4()),
                            project_id=project_path,
                            role="assistant",
                            message_type="thinking",
                            content=accumulated_reasoning,
                            metadata_json={
                                "session_id": session_id,
                                "cli_type": self.cli_type.value,
                                "event_index": event_count,
                                "hidden_from_ui": True
                            },
                            session_id=session_id,
                            created_at=datetime.utcnow()
                        )
                        accumulated_reasoning = ""

                    # Safety check: yield any remaining text
                    if accumulated_text:
                        is_subagent_event = event_session_id != opencode_session_id
                        yield Message(
                            id=str(uuid.uuid4()),
                            project_id=project_path,
                            role="assistant",
                            message_type="chat",
                            content=accumulated_text,
                            metadata_json={
                                "session_id": session_id,
                                "message_id": info.get('id'),
                                "cli_type": self.cli_type.value,
                                "event_index": event_count,
                                "hidden_from_ui": is_subagent_event
                            },
                            session_id=session_id,
                            created_at=datetime.utcnow()
                        )
                        accumulated_text = ""
                   
                    # Send final "done" message before terminating
                    main_agent = session_agents.get(opencode_session_id, 'unknown')
                    main_agent_cost = agent_costs.get(main_agent, 0.0)
                    subagent_costs = {k: v for k, v in agent_costs.items() if k != main_agent}
                    subagent_total = sum(subagent_costs.values())
                    
                    yield Message(
                        id=str(uuid.uuid4()),
                        project_id=project_path,
                        role="system",
                        message_type="result",
                        content="\nSession completed successfully",
                        metadata_json={
                            "session_id": session_id,
                            "message_id": info.get('id'),
                            "event_type": "session.idle",
                            "final_message": True,
                            "event_index": event_count,
                            "session_completed": True,
                            "total_cost_usd": total_cost,
                            "message_count": len(message_costs),
                            "input_tokens": total_tokens["input_tokens"],
                            "output_tokens": total_tokens["output_tokens"],
                            "cache_creation_input_tokens": total_tokens["cache_creation_input_tokens"],
                            "cache_read_input_tokens": total_tokens["cache_read_input_tokens"],
                            "main_agent": main_agent,
                            "main_agent_cost_usd": main_agent_cost,
                            "subagent_total_cost_usd": subagent_total,
                            "agent_costs": agent_costs,
                            "session_hierarchy": session_hierarchy,
                            "hidden_from_ui": True,
                            "cli_type": self.cli_type.value,
                        },
                        session_id=session_id,
                        created_at=datetime.utcnow()
                    )
                    logger.info(f"{TAG} ✅ Session completed successfully - Stream terminated")
                    session_completed = True
                    break

                # Error Handling - terminates session immediately
                elif event_type == 'session.error':
                    error_msg = str(properties.get('error', 'Unknown error'))
                    logger.error(f"{TAG} Session error: {error_msg}")
                    logger.debug(f"{TAG} Full error event: {event}")
                    yield Message(
                        id=str(uuid.uuid4()),
                        project_id=project_path,
                        role="assistant",
                        message_type="error",
                        content=f"Session error: {error_msg}",
                        metadata_json={"session_id": session_id, "error": error_msg, "event_index": event_count, "full_event": event},
                        session_id=session_id,
                        created_at=datetime.utcnow()
                    )
                    break  # Terminate session immediately on error

            except Exception as e:
                logger.error(f"{TAG} Error processing event: {e}")
                import traceback
                logger.error(traceback.format_exc())
                continue

        logger.debug(f"{TAG} Stream ended: {event_count} events, completed={session_completed}")

        if event_count == 0:
            yield Message(
                id=str(uuid.uuid4()),
                project_id=project_path,
                role="assistant",
                message_type="error",
                content="No events received from stream",
                metadata_json={"session_id": session_id, "error": "no_events"},
                session_id=session_id,
                created_at=datetime.utcnow()
            )