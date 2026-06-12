from pydantic import BaseModel

from app.models.enums import TicketCategory, TicketPriority


class TicketAIRequest(BaseModel):
    ticket_id: int


class AISuggestionResponse(BaseModel):
    ticket_id: int
    suggestion: str
    ai_log_id: int
    tokens_used: int | None
    latency_ms: int


class AISummaryResponse(BaseModel):
    ticket_id: int
    summary: str
    ai_log_id: int
    tokens_used: int | None
    latency_ms: int


class AIClassificationResponse(BaseModel):
    ticket_id: int
    category: TicketCategory
    priority: TicketPriority
    sentiment: str
    reasoning: str
    ai_log_id: int
    tokens_used: int | None
    latency_ms: int
