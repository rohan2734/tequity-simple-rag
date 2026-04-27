from fastapi import APIRouter
from fastapi.responses import JSONResponse

from backend.config import get_config, update_config

router = APIRouter(prefix="/config", tags=["config"])


@router.get("")
def read_config():
    return get_config().model_dump()


@router.put("")
def write_config(payload: dict):
    try:
        cfg = update_config(payload)
        return cfg.model_dump()
    except Exception as exc:
        return JSONResponse(status_code=422, content={"error": str(exc)})
