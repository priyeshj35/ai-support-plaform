from datetime import datetime

from pydantic import BaseModel


class AILogCreate(BaseModel):
    ticket_id: int
    prompt: str
    response: str
    tokens_used: int | None = None
    latency_ms: int | None = None


class AILogRead(BaseModel):
    id: int
    ticket_id: int
    prompt: str
    response: str
    tokens_used: int | None
    latency_ms: int | None
    created_at: datetime

    model_config = {"from_attributes": True}
