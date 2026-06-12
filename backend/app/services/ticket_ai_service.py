import json
from time import perf_counter
from typing import Callable, TypeVar

from openai import OpenAI
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.ai.client import get_openai_client
from app.ai.support_assistant import classify_ticket, summarize_ticket, suggest_reply
from app.models.enums import TicketCategory, TicketPriority
from app.models.ai_log import AILog
from app.models.message import Message
from app.models.ticket import Ticket

T = TypeVar("T")


class TicketNotFoundError(ValueError):
    pass


class AILogNotFoundError(ValueError):
    pass


def build_ticket_context(ticket: Ticket) -> str:
    message_lines = []
    for message in ticket.messages:
        source = "AI" if message.is_ai_generated else f"User {message.sender_id}"
        message_lines.append(f"- {source}: {message.content}")

    messages = "\n".join(message_lines) if message_lines else "No messages yet."

    return (
        f"Ticket ID: {ticket.id}\n"
        f"Title: {ticket.title}\n"
        f"Description: {ticket.description}\n"
        f"Status: {ticket.status.value}\n"
        f"Priority: {ticket.priority.value}\n"
        f"Category: {ticket.category.value}\n"
        f"Messages:\n{messages}"
    )


def get_ticket_with_messages(db: Session, ticket_id: int) -> Ticket:
    ticket = db.scalar(
        select(Ticket)
        .options(selectinload(Ticket.messages).selectinload(Message.sender))
        .where(Ticket.id == ticket_id)
    )
    if ticket is None:
        raise TicketNotFoundError("Ticket not found.")
    return ticket


def run_and_log_ai_call(
    db: Session,
    ticket: Ticket,
    prompt: str,
    call: Callable[[OpenAI, str], tuple[T, int | None]],
) -> tuple[T, AILog]:
    client = get_openai_client()
    started_at = perf_counter()
    try:
        result, tokens_used = call(client, prompt)
    except Exception as exc:
        latency_ms = int((perf_counter() - started_at) * 1000)
        ai_log = AILog(
            ticket_id=ticket.id,
            prompt=prompt,
            response=f"ERROR: {type(exc).__name__}",
            tokens_used=None,
            latency_ms=latency_ms,
        )
        db.add(ai_log)
        db.commit()
        raise
    else:
        latency_ms = int((perf_counter() - started_at) * 1000)
        ai_log = AILog(
            ticket_id=ticket.id,
            prompt=prompt,
            response=json.dumps(result) if isinstance(result, dict) else str(result),
            tokens_used=tokens_used,
            latency_ms=latency_ms,
        )
        db.add(ai_log)
        db.commit()
        db.refresh(ai_log)

        return result, ai_log


def generate_reply_suggestion(db: Session, ticket_id: int) -> tuple[str, AILog]:
    ticket = get_ticket_with_messages(db, ticket_id)
    context = build_ticket_context(ticket)
    return run_and_log_ai_call(db, ticket, context, suggest_reply)


def generate_ticket_summary(db: Session, ticket_id: int) -> tuple[str, AILog]:
    ticket = get_ticket_with_messages(db, ticket_id)
    context = build_ticket_context(ticket)
    return run_and_log_ai_call(db, ticket, context, summarize_ticket)


def generate_ticket_classification(db: Session, ticket_id: int) -> tuple[dict[str, str], AILog]:
    ticket = get_ticket_with_messages(db, ticket_id)
    context = build_ticket_context(ticket)
    classification, ai_log = run_and_log_ai_call(db, ticket, context, classify_ticket)

    ticket.category = TicketCategory(classification["category"])
    ticket.priority = TicketPriority(classification["priority"])
    db.commit()
    db.refresh(ai_log)

    return classification, ai_log


def list_ai_logs(db: Session, ticket_id: int | None = None) -> list[AILog]:
    query = select(AILog).order_by(AILog.created_at.desc())
    if ticket_id is not None:
        query = query.where(AILog.ticket_id == ticket_id)
    return list(db.scalars(query))


def get_ai_log(db: Session, ai_log_id: int) -> AILog:
    ai_log = db.get(AILog, ai_log_id)
    if ai_log is None:
        raise AILogNotFoundError("AI log not found.")
    return ai_log
