from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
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
