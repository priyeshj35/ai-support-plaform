from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.ai.client import OpenAIConfigurationError
from app.db.database import get_db
from app.schemas.ai import (
    AIClassificationResponse,
    AISuggestionResponse,
    AISummaryResponse,
    TicketAIRequest,
)
from app.schemas.ai_log import AILogRead
from app.services.ticket_ai_service import (
    AILogNotFoundError,
    TicketNotFoundError,
    generate_reply_suggestion,
    generate_ticket_classification,
    generate_ticket_summary,
    get_ai_log,
    list_ai_logs,
)

router = APIRouter()


def map_ai_error(exc: Exception) -> HTTPException:
    if isinstance(exc, TicketNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, AILogNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, OpenAIConfigurationError):
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OpenAI is not configured. Set OPENAI_API_KEY in backend/.env.",
        )
    return HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail="AI provider request failed.",
    )


@router.get("/logs", response_model=list[AILogRead])
def list_ai_logs_endpoint(
    ticket_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[AILogRead]:
    return list_ai_logs(db, ticket_id=ticket_id)


@router.get("/logs/{ai_log_id}", response_model=AILogRead)
def get_ai_log_endpoint(ai_log_id: int, db: Session = Depends(get_db)) -> AILogRead:
    try:
        return get_ai_log(db, ai_log_id)
    except Exception as exc:
        raise map_ai_error(exc) from exc


@router.post("/suggest-reply", response_model=AISuggestionResponse)
def suggest_reply_endpoint(payload: TicketAIRequest, db: Session = Depends(get_db)) -> AISuggestionResponse:
    try:
        suggestion, ai_log = generate_reply_suggestion(db, payload.ticket_id)
    except Exception as exc:
        raise map_ai_error(exc) from exc

    return AISuggestionResponse(
        ticket_id=payload.ticket_id,
        suggestion=suggestion,
        ai_log_id=ai_log.id,
        tokens_used=ai_log.tokens_used,
        latency_ms=ai_log.latency_ms or 0,
    )


@router.post("/classify-ticket", response_model=AIClassificationResponse)
def classify_ticket_endpoint(payload: TicketAIRequest, db: Session = Depends(get_db)) -> AIClassificationResponse:
    try:
        classification, ai_log = generate_ticket_classification(db, payload.ticket_id)
    except Exception as exc:
        raise map_ai_error(exc) from exc

    return AIClassificationResponse(
        ticket_id=payload.ticket_id,
        category=classification["category"],
        priority=classification["priority"],
        sentiment=classification["sentiment"],
        reasoning=classification["reasoning"],
        ai_log_id=ai_log.id,
        tokens_used=ai_log.tokens_used,
        latency_ms=ai_log.latency_ms or 0,
    )


@router.post("/summarize-ticket", response_model=AISummaryResponse)
def summarize_ticket_endpoint(payload: TicketAIRequest, db: Session = Depends(get_db)) -> AISummaryResponse:
    try:
        summary, ai_log = generate_ticket_summary(db, payload.ticket_id)
    except Exception as exc:
        raise map_ai_error(exc) from exc

    return AISummaryResponse(
        ticket_id=payload.ticket_id,
        summary=summary,
        ai_log_id=ai_log.id,
        tokens_used=ai_log.tokens_used,
        latency_ms=ai_log.latency_ms or 0,
    )
