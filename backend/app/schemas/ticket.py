from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import TicketCategory, TicketPriority, TicketStatus
from app.schemas.message import MessageRead


class TicketCreate(BaseModel):
    title: str
    description: str
    customer_id: int
    priority: TicketPriority = TicketPriority.MEDIUM
    category: TicketCategory = TicketCategory.GENERAL


class TicketUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: TicketStatus | None = None
    priority: TicketPriority | None = None
    category: TicketCategory | None = None
    assigned_to: int | None = None


class TicketRead(BaseModel):
    id: int
    title: str
    description: str
    status: TicketStatus
    priority: TicketPriority
    category: TicketCategory
    customer_id: int
    assigned_to: int | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TicketDetail(TicketRead):
    messages: list[MessageRead] = Field(default_factory=list)
