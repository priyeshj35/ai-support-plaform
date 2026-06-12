from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

import app.models
from app.api.router import api_router
from app.db.database import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="AI Support Platform API", lifespan=lifespan)

@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "AI Support Platform API"}


app.include_router(api_router)
