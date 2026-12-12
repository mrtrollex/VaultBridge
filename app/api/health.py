from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Request, Response, status
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from app.services.knowledge_spaces import DEFAULT_SPACE_ID, SpaceError

router = APIRouter()


class HealthResponse(BaseModel):
    ok: bool
    vault_exists: bool
    semantic_index_ready: bool
    semantic_index_state: Literal["uninitialized", "indexing", "ready", "error"]
    semantic_search_available: bool
    semantic_indexer_running: bool
    full_sync_required: bool
    indexed_notes: int
    semantic_chunks: int
    vault_notes: int
    last_successful_sync: str | None


class NamedHealthResponse(BaseModel):
    ok: bool


class LivenessResponse(BaseModel):
    ok: Literal[True] = True


class ReadinessResponse(BaseModel):
    ready: bool


@router.get(
    "/health/live",
    operation_id="livenessCheck",
    tags=["system"],
    response_model=LivenessResponse,
)
def liveness() -> LivenessResponse:
    return LivenessResponse()


@router.get(
    "/health/ready",
    operation_id="readinessCheck",
    tags=["system"],
    response_model=ReadinessResponse,
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": ReadinessResponse}},
)
def readiness(
    response: Response,
    request: Request,
) -> ReadinessResponse:
    operations = request.app.state.space_operations
    ready = (operations._admission is not None and operations._admission.running
             and operations.probe_default_readiness())
    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return ReadinessResponse(ready=ready)


@router.get(
    "/health",
    operation_id="healthCheck",
    tags=["system"],
    response_model=HealthResponse | NamedHealthResponse,
)
def health(
    request: Request,
) -> HealthResponse | NamedHealthResponse:
    if request.app.state.settings.knowledge_spaces_json is not None:
        admission = request.app.state.space_operations._admission
        return NamedHealthResponse(ok=admission is not None and admission.running)
    return _default_health(request.app.state.space_runtime)


def _default_health(runtime) -> HealthResponse:
    try:
        with runtime.operations._admit():
            if DEFAULT_SPACE_ID not in runtime.registry._by_id:
                raise SpaceError("unavailable_space")
            owners = runtime.operations._owners(runtime.registry._binding(DEFAULT_SPACE_ID))
            if owners._definition.policy.indexing == "disabled":
                return HealthResponse(
                    ok=True, vault_exists=owners.vault.vault_exists(), semantic_index_ready=False,
                    semantic_index_state="uninitialized", semantic_search_available=False,
                    semantic_indexer_running=False, full_sync_required=False, indexed_notes=0,
                    semantic_chunks=0, vault_notes=owners.vault.count_notes(), last_successful_sync=None,
                )
            status = owners.semantic.health_status()
            indexer = owners.scheduler.status() if owners.scheduler is not None else None
            return HealthResponse(
                ok=True, vault_exists=owners.vault.vault_exists(),
                semantic_index_ready=status.state.value == "ready", semantic_index_state=status.state.value,
                semantic_search_available=status.search_available,
                semantic_indexer_running=indexer is not None and indexer.running,
                full_sync_required=indexer is not None and indexer.requires_full_sync,
                indexed_notes=status.indexed_notes,
                semantic_chunks=status.semantic_chunks, vault_notes=owners.vault.count_notes(),
                last_successful_sync=status.last_successful_sync,
            )
    except (OSError, SpaceError):
        return HealthResponse(
            ok=True, vault_exists=False, semantic_index_ready=False, semantic_index_state="uninitialized",
            semantic_search_available=False, semantic_indexer_running=False, full_sync_required=True,
            indexed_notes=0, semantic_chunks=0, vault_notes=0, last_successful_sync=None,
        )


@router.get("/privacy", response_class=PlainTextResponse, include_in_schema=False)
def privacy() -> str:
    return (
        "VaultBridge stores request content only as Markdown files in the configured vault. "
        "It does not intentionally send vault data to third parties. Access is protected by an API key."
    )
