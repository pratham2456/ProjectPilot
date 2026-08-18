from fastapi import APIRouter, HTTPException

from app.config import DEFAULT_PROJECT_ID
from app.agent import orchestrator
from app.agent.bedrock_client import embed_text
from app.db import memory_repo
from app.models.schemas import (
    ChatRequest, ChatResponse, MemoryCreate, MemorySearchRequest, OutcomeUpdate,
)

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    project_id = req.project_id or DEFAULT_PROJECT_ID
    if not req.message.strip():
        raise HTTPException(400, "message is required")
    result = orchestrator.ask(req.message, project_id=project_id)
    return ChatResponse(
        answer=result.answer,
        used_memories=result.used_memories,
        trace=[{"label": s.label, "detail": s.detail} for s in result.trace],
    )


@router.get("/memories")
def get_memories(project_id: str = DEFAULT_PROJECT_ID):
    return memory_repo.list_memories(project_id=project_id)


@router.post("/memories")
def create_memory(req: MemoryCreate):
    project_id = req.project_id or DEFAULT_PROJECT_ID
    memory = orchestrator.remember(
        type_=req.type,
        title=req.title,
        description=req.description,
        solution=req.solution,
        outcome=req.outcome,
        project_id=project_id,
    )
    return memory


@router.patch("/memories/{memory_id}/outcome")
def patch_outcome(memory_id: str, req: OutcomeUpdate):
    updated = memory_repo.update_outcome(memory_id, req.outcome)
    if not updated:
        raise HTTPException(404, "memory not found")
    return updated


@router.post("/memories/search")
def search_memories(req: MemorySearchRequest):
    project_id = req.project_id or DEFAULT_PROJECT_ID
    embedding = embed_text(req.query)
    results = memory_repo.search_similar_memories(
        embedding, project_id=project_id, top_k=req.top_k or 10, threshold=0.0
    )
    return results


@router.get("/dashboard")
def dashboard(project_id: str = DEFAULT_PROJECT_ID):
    counts = memory_repo.memory_counts(project_id=project_id)
    recent = memory_repo.list_memories(project_id=project_id)[:5]
    return {"counts": counts, "recent": recent}
