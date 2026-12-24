"""HTTP controls for policy-limited self-improvement discovery."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ultron.server.self_improvement import PolicyError

router = APIRouter(prefix="/api/self-improvement", tags=["self-improvement"])


class RequestBody(BaseModel):
    request: str = Field(min_length=3, max_length=2000)


class EnabledBody(BaseModel):
    enabled: bool


class RollbackBody(BaseModel):
    repository: str = Field(min_length=3, max_length=200)


def _service(request: Request) -> Any:
    service = getattr(request.app.state, "self_improvement_service", None)
    if service is None:
        raise HTTPException(
            status_code=503,
            detail="Configure [self_development] to use self-improvement controls",
        )
    return service


@router.get("/status")
def get_status(request: Request) -> dict[str, Any]:
    return _service(request).status()


@router.get("/audit")
def get_audit(request: Request, limit: int = 100) -> list[dict[str, Any]]:
    try:
        return _service(request).audit_log(limit)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/requests")
def submit_request(body: RequestBody, request: Request) -> dict[str, str]:
    service = _service(request)
    try:
        return service.submit_request(body.request)
    except PolicyError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/run")
def run_discovery(request: Request) -> dict[str, Any]:
    try:
        return _service(request).run_once()
    except PolicyError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/rollback")
def rollback_candidate(body: RollbackBody, request: Request) -> dict[str, Any]:
    try:
        return _service(request).rollback(body.repository)
    except PolicyError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/enabled")
def set_enabled(body: EnabledBody, request: Request) -> dict[str, Any]:
    service = _service(request)
    try:
        service.set_enabled(body.enabled)
    except PolicyError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return service.status()
