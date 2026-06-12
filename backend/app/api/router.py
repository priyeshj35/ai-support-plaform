from fastapi import APIRouter

from app.api.routes import ai, health, messages, tickets, users

api_router = APIRouter(prefix="/api")
api_router.include_router(health.router, tags=["health"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(tickets.router, prefix="/tickets", tags=["tickets"])
api_router.include_router(messages.router, prefix="/tickets", tags=["messages"])
api_router.include_router(ai.router, prefix="/ai", tags=["ai"])
