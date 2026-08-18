from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ChatRequest(BaseModel):
    message: str
    project_id: Optional[str] = None


class TraceStepOut(BaseModel):
    label: str
    detail: str = ""


class MemoryOut(BaseModel):
    id: str
    type: str
    title: str
    description: str
    solution: Optional[str] = None
    outcome: Optional[str] = None
    created_at: datetime
    similarity: Optional[float] = None


class ChatResponse(BaseModel):
    answer: str
    used_memories: list[MemoryOut]
    trace: list[TraceStepOut]


class MemoryCreate(BaseModel):
    type: str
    title: str
    description: str
    solution: Optional[str] = None
    outcome: Optional[str] = None
    project_id: Optional[str] = None


class MemorySearchRequest(BaseModel):
    query: str
    project_id: Optional[str] = None
    top_k: Optional[int] = None


class OutcomeUpdate(BaseModel):
    outcome: str
