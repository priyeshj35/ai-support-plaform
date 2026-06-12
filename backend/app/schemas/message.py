from datetime import datetime

from pydantic import BaseModel


class MessageCreate(BaseModel):
    sender_id: int
    content: str
    is_ai_generated: bool = False


class MessageRead(BaseModel):
    id: int
    ticket_id: int
    sender_id: int
    content: str
    is_ai_generated: bool
    created_at: datetime

    model_config = {"from_attributes": True}
