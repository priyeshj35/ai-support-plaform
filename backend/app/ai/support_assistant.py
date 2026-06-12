import json
from typing import Any

from openai import OpenAI

from app.ai.prompts import (
    CLASSIFICATION_INSTRUCTIONS,
    SUMMARY_INSTRUCTIONS,
    SUPPORT_ASSISTANT_INSTRUCTIONS,
)
from app.core.config import get_settings
from app.models.enums import TicketCategory, TicketPriority

CLASSIFICATION_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "category": {
            "type": "string",
            "enum": [item.value for item in TicketCategory],
            "description": "The most appropriate operational category for the ticket.",
        },
        "priority": {
            "type": "string",
            "enum": [item.value for item in TicketPriority],
            "description": "The urgency level the support team should apply.",
        },
        "sentiment": {
            "type": "string",
            "enum": ["positive", "neutral", "confused", "frustrated", "angry"],
            "description": "The customer's emotional tone.",
        },
        "reasoning": {
            "type": "string",
            "description": "A short explanation for the classification.",
        },
    },
    "required": ["category", "priority", "sentiment", "reasoning"],
    "additionalProperties": False,
}


def extract_usage_total(response: Any) -> int | None:
    usage = getattr(response, "usage", None)
    if usage is None:
        return None
    return getattr(usage, "total_tokens", None)


def suggest_reply(client: OpenAI, ticket_context: str) -> tuple[str, int | None]:
    settings = get_settings()
    response = client.responses.create(
        model=settings.openai_model,
        instructions=SUPPORT_ASSISTANT_INSTRUCTIONS,
        input=(
            "Draft a support-agent reply for this ticket. "
            "Keep it human-review ready and avoid promising actions that require verification.\n\n"
            f"{ticket_context}"
        ),
    )
    return response.output_text, extract_usage_total(response)


def summarize_ticket(client: OpenAI, ticket_context: str) -> tuple[str, int | None]:
    settings = get_settings()
    response = client.responses.create(
        model=settings.openai_model,
        instructions=SUMMARY_INSTRUCTIONS,
        input=f"Summarize this support ticket for an agent:\n\n{ticket_context}",
    )
    return response.output_text, extract_usage_total(response)


def classify_ticket(client: OpenAI, ticket_context: str) -> tuple[dict[str, str], int | None]:
    settings = get_settings()
    response = client.responses.create(
        model=settings.openai_model,
        instructions=CLASSIFICATION_INSTRUCTIONS,
        input=f"Classify this support ticket:\n\n{ticket_context}",
        text={
            "format": {
                "type": "json_schema",
                "name": "ticket_classification",
                "strict": True,
                "schema": CLASSIFICATION_SCHEMA,
            }
        },
    )
    return json.loads(response.output_text), extract_usage_total(response)
