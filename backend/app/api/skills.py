from fastapi import APIRouter, Depends, HTTPException
from typing import List, Dict, Any
from pydantic import BaseModel, Field
from app.services.config_manager import ConfigManager

router = APIRouter()

class SkillConfig(BaseModel):
    name: str = Field(..., description="Unique name of the skill")
    description: str = Field("", description="Description of what the skill does")
    tools: List[str] = Field(default_factory=list, description="List of tools allowed for this skill")
    promptTemplate: str = Field("", description="Name of the prompt template to use")
    contextFiles: List[str] = Field(default_factory=list, description="List of context files or patterns")
    tags: List[str] = Field(default_factory=list, description="Tags for categorization")

def get_config_manager():
    return ConfigManager()

@router.get("/", response_model=List[Dict[str, Any]])
async def list_skills(manager: ConfigManager = Depends(get_config_manager)):
    return manager.list_skills()

@router.get("/{name}", response_model=Dict[str, Any])
async def get_skill(name: str, manager: ConfigManager = Depends(get_config_manager)):
    try:
        return manager.get_skill(name)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Skill not found")

@router.post("/{name}")
async def create_skill(name: str, config: SkillConfig, manager: ConfigManager = Depends(get_config_manager)):
    if name != config.name:
        raise HTTPException(status_code=400, detail="Path parameter name match body name")
    config_dict = config.model_dump()
    manager.save_skill(name, config_dict)
    return {"status": "created", "name": name}

@router.put("/{name}")
async def update_skill(name: str, config: SkillConfig, manager: ConfigManager = Depends(get_config_manager)):
    try:
        manager.get_skill(name)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Skill not found")
        
    if name != config.name:
        raise HTTPException(status_code=400, detail="Path parameter name match body name")

    config_dict = config.model_dump()
    manager.save_skill(name, config_dict)
    return {"status": "updated", "name": name}

@router.delete("/{name}")
async def delete_skill(name: str, manager: ConfigManager = Depends(get_config_manager)):
    manager.delete_skill(name)
    return {"status": "deleted", "name": name}
