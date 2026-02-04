from fastapi import APIRouter, Depends, HTTPException
from typing import List, Dict, Any
from pydantic import BaseModel
from app.services.config_manager import ConfigManager

router = APIRouter()

class AgentConfig(BaseModel):
    model: str
    temperature: float = 0
    maxIterations: int = 20
    systemPrompt: str
    tools: Dict[str, bool] = {}
    permissions: Dict[str, str] = {}

def get_config_manager():
    return ConfigManager()

@router.get("/", response_model=List[Dict[str, Any]])
async def list_agents(manager: ConfigManager = Depends(get_config_manager)):
    return manager.list_agents()

@router.get("/{name}", response_model=Dict[str, Any])
async def get_agent(name: str, manager: ConfigManager = Depends(get_config_manager)):
    try:
        return manager.get_agent(name)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Agent not found")

@router.post("/{name}")
async def create_agent(name: str, config: AgentConfig, manager: ConfigManager = Depends(get_config_manager)):
    # Convert Pydantic model to dict
    config_dict = config.model_dump()
    manager.save_agent(name, config_dict)
    return {"status": "created", "name": name}

@router.put("/{name}")
async def update_agent(name: str, config: AgentConfig, manager: ConfigManager = Depends(get_config_manager)):
    # Check if exists first
    try:
        manager.get_agent(name)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Agent not found")
        
    config_dict = config.model_dump()
    manager.save_agent(name, config_dict)
    return {"status": "updated", "name": name}

@router.delete("/{name}")
async def delete_agent(name: str, manager: ConfigManager = Depends(get_config_manager)):
    manager.delete_agent(name)
    return {"status": "deleted", "name": name}
