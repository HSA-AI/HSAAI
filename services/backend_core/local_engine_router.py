from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel, Field
from backend_core.security.rbac import require_permission
from backend_core.local_engines import dialogue, intent

router = APIRouter(
    prefix="/v1/local-engines",
    tags=["HSAAI Engines"],
    dependencies=[
        Depends(require_permission("chat:write"))
    ]
)

class EngineRequest(BaseModel):
    message: str = Field(min_length=1, max_length=300)

@router.post("/{engine_id}")
def infer(
    engine_id: Literal["hsaai_dialogue", "hsaai_intent"],
    payload: EngineRequest
):
    message = payload.message.strip()

    if not message:
        raise HTTPException(422, "Empty message")

    try:
        result = (
            dialogue(message)
            if engine_id == "hsaai_dialogue"
            else intent(message)
        )
    except (ImportError, OSError, ValueError):
        raise HTTPException(
            503, "Local neural inference unavailable"
        ) from None

    return {
        "engine_id": engine_id,
        "result": result
    }


# Separate opt-in research endpoint: existing model IDs and response contracts are unchanged.
import os
from threading import BoundedSemaphore
from backend_core.db.database import SessionLocal
from backend_core.department_agents.service import list_agents, user_can_use_agent
from common.security.request_policy import verified_scope
from unified_runtime.runtime import Runtime, RuntimeUnavailable

_pilot_slots = BoundedSemaphore(1)

class UnifiedPlanRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    synthetic_demo: bool = False

@router.post("/unified/plan")
def unified_plan(payload: UnifiedPlanRequest, claims: dict = Depends(require_permission("agents:admin"))):
    if os.getenv("HSAAI_UNIFIED_PILOT", "0") != "1":
        raise HTTPException(503, "Unified pilot disabled")
    if "hsaai_admin" not in (claims.get("roles") or []):
        raise HTTPException(403, "Pilot restricted to platform administrators")
    try:
        tenant, workspace = verified_scope(claims)
    except ValueError:
        raise HTTPException(403, "Verified scope required") from None
    if not _pilot_slots.acquire(blocking=False):
        raise HTTPException(429, "Unified pilot busy")
    try:
        with SessionLocal() as db:
            allowed = {a.key for a in list_agents(db, tenant, workspace) if user_can_use_agent(claims, a)}
        from unified_runtime.registry import CATALOG_KEYS
        allowed.intersection_update(CATALOG_KEYS.values())
        return Runtime(os.getenv("HSAAI_UNIFIED_BUNDLE", "")).plan(payload.message, allowed_agents=allowed, demo=payload.synthetic_demo)
    except (RuntimeUnavailable, OSError):
        raise HTTPException(503, "Unified neural inference unavailable") from None
    except ValueError:
        raise HTTPException(422, "Invalid pilot request") from None
    finally:
        _pilot_slots.release()


from backend_core.pulse_enterprise import search_evidence, EvidenceUnavailable
from pydantic import ConfigDict

class PulseSearchRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    query: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=3, ge=1, le=5, strict=True)

@router.post('/unified/knowledge/search')
def pulse_search(payload: PulseSearchRequest, authorization: str | None = Header(default=None),
                 claims: dict = Depends(require_permission('knowledge:read'))):
    return _pulse_search(payload, authorization, claims, graph=False)


@router.post('/unified/knowledge/graph/search', dependencies=[Depends(require_permission('knowledge:read'))])
def pulse_graph_search(payload: PulseSearchRequest, authorization: str | None = Header(default=None),
                       claims: dict = Depends(require_permission('graph:read'))):
    # The graph pilot requires both graph and knowledge permissions. Admin is still mandatory.
    return _pulse_search(payload, authorization, claims, graph=True)


def _pulse_search(payload, authorization, claims, *, graph):
    if graph and os.getenv('HSAAI_PULSE_GRAPH_PILOT', '0') != '1':
        raise HTTPException(503, 'Pulse graph pilot disabled')
    if os.getenv('HSAAI_UNIFIED_PILOT', '0') != '1' or os.getenv('HSAAI_PULSE_RAG_PILOT', '0') != '1':
        raise HTTPException(503, 'Pulse RAG pilot disabled')
    if 'hsaai_admin' not in (claims.get('roles') or []):
        raise HTTPException(403, 'Pilot restricted to platform administrators')
    try:
        verified_scope(claims)
        if not claims.get('sub') or not authorization:
            raise ValueError('Missing identity')
    except ValueError:
        raise HTTPException(403, 'Verified identity and scope required') from None
    if not _pilot_slots.acquire(blocking=False):
        raise HTTPException(429, 'Unified pilot busy')
    try:
        return search_evidence(payload.query, payload.top_k, claims, authorization,
                               Runtime(os.getenv('HSAAI_UNIFIED_BUNDLE', '')), **({'graph': True} if graph else {}))
    except (RuntimeUnavailable, EvidenceUnavailable, OSError):
        raise HTTPException(503, 'Pulse evidence unavailable') from None
    except ValueError:
        raise HTTPException(422, 'Invalid pilot request') from None
    finally:
        _pilot_slots.release()


from backend_core import enterprise_tools

class ToolPreviewRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    tool_id: str = Field(min_length=1,max_length=80)
    arguments: dict[str, str | int] = Field(max_length=8)

@router.get('/unified/tools')
def tool_catalog(claims: dict = Depends(require_permission('agents:execute'))):
    try:
        return enterprise_tools.catalog(claims)
    except enterprise_tools.ToolDenied:
        raise HTTPException(403,'Tool access denied') from None
    except enterprise_tools.ToolUnavailable:
        raise HTTPException(503,'Tool catalog unavailable') from None

@router.post('/unified/tools/preview')
def tool_preview(payload: ToolPreviewRequest, claims: dict = Depends(require_permission('agents:execute'))):
    if not _pilot_slots.acquire(blocking=False):
        raise HTTPException(429,'Unified pilot busy')
    try:
        return enterprise_tools.execute_preview(payload.tool_id,payload.arguments,claims)
    except enterprise_tools.ToolDenied:
        raise HTTPException(403,'Tool access denied') from None
    except enterprise_tools.ToolUnavailable:
        raise HTTPException(503,'Tool preview unavailable') from None
    except ValueError:
        raise HTTPException(422,'Invalid tool or arguments') from None
    finally:
        _pilot_slots.release()
