from fastapi import APIRouter, Depends, HTTPException
from typing import List, Dict, Any
from pydantic import BaseModel
from app.services.config_manager import ConfigManager

router = APIRouter()

class WorkflowStep(BaseModel):
    name: str
    agent: str
    instruction: str
    
class WorkflowConfig(BaseModel):
    name: str
    description: str = ""
    steps: List[WorkflowStep] = []

def get_config_manager():
    return ConfigManager()

@router.get("/", response_model=List[Dict[str, Any]])
async def list_workflows(manager: ConfigManager = Depends(get_config_manager)):
    return manager.list_workflows()

@router.get("/{name}", response_model=Dict[str, Any])
async def get_workflow(name: str, manager: ConfigManager = Depends(get_config_manager)):
    try:
        return manager.get_workflow(name)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Workflow not found")

@router.post("/{name}")
async def create_workflow(name: str, config: WorkflowConfig, manager: ConfigManager = Depends(get_config_manager)):
    config_dict = config.model_dump()
    manager.save_workflow(name, config_dict)
    return {"status": "created", "name": name}

@router.put("/{name}")
async def update_workflow(name: str, config: WorkflowConfig, manager: ConfigManager = Depends(get_config_manager)):
    try:
        manager.get_workflow(name)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Workflow not found")
        
    config_dict = config.model_dump()
    manager.save_workflow(name, config_dict)
    return {"status": "updated", "name": name}

@router.delete("/{name}")
async def delete_workflow(name: str, manager: ConfigManager = Depends(get_config_manager)):
    manager.delete_workflow(name)
    return {"status": "deleted", "name": name}

@router.post("/{name}/execute")
async def execute_workflow(name: str, manager: ConfigManager = Depends(get_config_manager)):
    """Execute a workflow (stub for now, will implement full logic in Phase 5)"""
    try:
        workflow = manager.get_workflow(name)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    # Placeholder for actual execution logic
    # In Phase 5, we will implement MultiAgentExecutor here
    return {
        "status": "started",
        "workflow": name,
        "message": "Workflow execution started (stub)"
    }
