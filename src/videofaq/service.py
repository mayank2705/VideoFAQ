"""Optional read-only HTTP operations. Deploy behind TLS."""

import sqlite3
from collections.abc import Mapping, Sequence
from pathlib import Path
from secrets import compare_digest

from pydantic import BaseModel, ConfigDict, Field

from .answers import Answer
from .api import VideoFAQ
from .models import SearchResult


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=1024)
    top_k: int = Field(5, ge=1, le=50)
    video_ids: list[str] | None = Field(None, max_length=100)


def create_app(tenants: Mapping[str, tuple[Path, Sequence[str]]]):
    """Map bearer tokens to server-owned database paths and allowed video IDs."""
    try:
        from fastapi import FastAPI, HTTPException, Security
        from fastapi.exceptions import RequestValidationError
        from fastapi.responses import JSONResponse
        from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
    except ImportError as exc:
        raise RuntimeError("Install videofaq[api] for HTTP search") from exc
    if not tenants or any(
        not token.strip() or not path.is_file() for token, (path, _) in tenants.items()
    ):
        raise ValueError("Configure nonempty tokens and existing tenant databases")
    api = FastAPI(title="VideoFAQ")

    @api.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({"detail": "Invalid search request"}, status_code=422)

    def execute(request, authorization, ask):
        authorization = (
            "Bearer " + authorization.credentials if authorization is not None else ""
        )
        for token, (path, allowed) in tenants.items():
            if compare_digest(authorization.encode(), ("Bearer " + token).encode()):
                if not path.is_file():
                    raise HTTPException(503, "Collection unavailable")
                try:
                    with VideoFAQ(path, authorized_video_ids=allowed) as app:
                        if ask:
                            return app.ask(
                                request.question, video_ids=request.video_ids
                            )
                        return app.search(
                            request.question, request.top_k, video_ids=request.video_ids
                        )
                except (sqlite3.Error, ValueError) as exc:
                    raise HTTPException(503, "Collection unavailable") from exc
        raise HTTPException(401, "Invalid token")

    @api.get("/health")
    def health():
        return {"alive": True}

    @api.get("/ready")
    def ready():
        for path, _ in tenants.values():
            if not path.is_file():
                raise HTTPException(503, "Collection unavailable")
        return {"ready": True}

    bearer = Security(HTTPBearer(auto_error=False))

    @api.post("/search")
    def search(
        request: Request, authorization: HTTPAuthorizationCredentials | None = bearer
    ) -> list[SearchResult]:
        return execute(request, authorization, False)

    @api.post("/ask")
    def ask(
        request: Request, authorization: HTTPAuthorizationCredentials | None = bearer
    ) -> Answer:
        return execute(request, authorization, True)

    return api
