from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.cors import CORSMiddleware
from app.api import health, agents, sessions, skills, prompts, workflows

app = FastAPI(title="OpenCode Studio Backend")

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, prefix="/health", tags=["health"])
app.include_router(agents.router, prefix="/api/agents", tags=["agents"])
app.include_router(sessions.router, prefix="/api/sessions", tags=["sessions"])
app.include_router(skills.router, prefix="/api/skills", tags=["skills"])
app.include_router(prompts.router, prefix="/api/prompts", tags=["prompts"])
app.include_router(workflows.router, prefix="/api/workflows", tags=["workflows"])

@app.get("/")
async def root():
    return {"message": "OpenCode Studio Backend API"}
