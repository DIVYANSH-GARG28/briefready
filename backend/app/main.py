from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.api.v1.routes import router as api_v1_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.security import RequestContextMiddleware
from app.db.session import check_db_ready

settings = get_settings()
configure_logging(settings.log_level)

app = FastAPI(
    title="BriefReady API",
    version="0.1.0",
    docs_url="/docs" if settings.app_env == "development" else None,
    redoc_url=None,
)

app.add_middleware(RequestContextMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
def ready() -> JSONResponse:
    db_ok, db_detail = check_db_ready()
    ai_configured = bool(settings.ai_api_key and not settings.ai_api_key.startswith("sk-dummy"))
    payload = {
        "status": "ready" if db_ok else "degraded",
        "checks": {
            "database": db_detail,
            "ai_configured": ai_configured,
        },
    }
    code = status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(status_code=code, content=payload)


app.include_router(api_v1_router, prefix=settings.api_v1_prefix)
