from fastapi import APIRouter, Depends, HTTPException, Body
from typing import List, Dict, Any
from pydantic import BaseModel
from app.services.config_manager import ConfigManager

router = APIRouter()

class PromptConfig(BaseModel):
    name: str
    content: str

def get_config_manager():
    return ConfigManager()

@router.get("/", response_model=List[Dict[str, str]])
async def list_prompts(manager: ConfigManager = Depends(get_config_manager)):
    return manager.list_prompts()

@router.get("/{name}", response_model=Dict[str, str])
async def get_prompt(name: str, manager: ConfigManager = Depends(get_config_manager)):
    try:
        return manager.get_prompt(name)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Prompt not found")

@router.post("/{name}")
async def create_prompt(name: str, config: PromptConfig, manager: ConfigManager = Depends(get_config_manager)):
    manager.save_prompt(name, config.content)
    return {"status": "created", "name": name}

@router.put("/{name}")
async def update_prompt(name: str, config: PromptConfig, manager: ConfigManager = Depends(get_config_manager)):
    try:
        manager.get_prompt(name)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Prompt not found")
        
    manager.save_prompt(name, config.content)
    return {"status": "updated", "name": name}

@router.delete("/{name}")
async def delete_prompt(name: str, manager: ConfigManager = Depends(get_config_manager)):
    manager.delete_prompt(name)
    return {"status": "deleted", "name": name}
