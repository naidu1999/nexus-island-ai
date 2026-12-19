from pydantic import BaseModel, Field
from typing import Optional, Literal

class ChatRequest(BaseModel):
    message: str
    provider: Literal["openai", "ollama", "gemini"] = "openai"
    model: str = "gpt-4o-mini"

class ChatResponse(BaseModel):
    reply: str
    provider: str
    model: str

class TaskStep(BaseModel):
    id: str
    title: str
    risk: Literal["low", "medium", "high"] = "low"
    requires_approval: bool = False

class PlanRequest(BaseModel):
    instruction: str

class PlanResponse(BaseModel):
    steps: list[TaskStep] = []
    summary: str = ""

class AuditEntry(BaseModel):
    time: str
    action: str
    permission: Optional[str] = None
    status: str
    result: Optional[str] = None
    risk: Optional[str] = None

class PermissionState(BaseModel):
    permissions: dict[str, bool] = Field(default_factory=dict)
