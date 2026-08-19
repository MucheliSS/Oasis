"""
Pechu AI — FastAPI application entry point.
"""

from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from fastapi import Depends
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.router import api_router
from app.api.interviews import router as interviews_router
from app.api.text_chat import router as text_chat_router
from app.api.monitor import router as monitor_router
from app.api.twilio import router as twilio_router
from app.config import settings
from app.database import engine, get_db
from app.redis import close_redis, get_redis
from app.websocket_security import origin_is_allowed


def production_configuration_errors() -> list[str]:
    """Return fail-closed configuration errors for an internet deployment."""
    if settings.app_env.lower() != "production":
        return []

    errors: list[str] = []
    if settings.debug:
        errors.append("DEBUG must be false")
    if (
        settings.secret_key == "change-me-to-a-random-secret-key"
        or len(settings.secret_key) < 32
    ):
        errors.append("SECRET_KEY must contain at least 32 characters")
    if not settings.auth_enabled:
        errors.append("AUTH_ENABLED must be true")
    if len(settings.auth_password) < 12:
        errors.append("AUTH_PASSWORD must contain at least 12 characters")
    if not settings.cors_origin_list:
        errors.append("CORS_ORIGINS must list at least one HTTPS origin")
    elif any(
        not origin_is_allowed(origin, settings.cors_origin_list)
        for origin in settings.cors_origin_list
    ):
        errors.append("CORS_ORIGINS must contain exact HTTPS origins without paths")
    if settings.twilio_auth_token and not settings.public_base_url.startswith("https://"):
        errors.append("PUBLIC_BASE_URL must be HTTPS when Twilio is configured")
    return errors


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup / shutdown lifecycle hook."""
    import asyncio
    from app.session_manager import session_cleanup_loop

    # ── Startup ──
    security_errors = production_configuration_errors()
    if security_errors:
        raise RuntimeError(
            "Unsafe production configuration: " + "; ".join(security_errors)
        )

    # Verify Redis is reachable
    redis = await get_redis()
    await redis.ping()

    # Start background session cleanup loop
    cleanup_task = asyncio.create_task(session_cleanup_loop(interval_seconds=60))

    yield

    # ── Shutdown ──
    cleanup_task.cancel()
    try:
        await cleanup_task
    except asyncio.CancelledError:
        pass

    await engine.dispose()
    await close_redis()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# ── CORS ──
allowed_origins = settings.cors_origin_list
if settings.debug:
    allowed_origins = list(dict.fromkeys([
        *allowed_origins,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]))

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── API Routes ───────────────────────────────────────────────
app.include_router(api_router)

# ── WebSocket Routes (outside /api prefix) ───────────────────
app.include_router(interviews_router)
app.include_router(text_chat_router)
app.include_router(monitor_router)

# ── Twilio Routes (voice webhook + media streams WebSocket) ──
app.include_router(twilio_router)


# ── Public Widget Config (no auth required) ──────────────────
@app.get("/api/widget/{widget_key}", tags=["widget"])
async def widget_config(widget_key: str, db: AsyncSession = Depends(get_db)):
    """
    Public endpoint for the interview widget to fetch its configuration.
    Returns title, description, colour, participant ID mode, etc.
    """
    from app.models.agent import Agent, AgentStatus as AS

    result = await db.execute(
        select(Agent).where(
            Agent.widget_key == widget_key,
            Agent.status == AS.ACTIVE.value,
        )
    )
    agent = result.scalar_one_or_none()
    if not agent:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Agent not found or inactive")

    _interview_mode = (
        agent.interview_mode.value
        if hasattr(agent.interview_mode, "value")
        else (agent.interview_mode or "free_form")
    )
    _pipeline_type = (
        agent.pipeline_type.value
        if hasattr(agent.pipeline_type, "value")
        else (agent.pipeline_type or "modular")
    )

    return {
        "widget_key": agent.widget_key,
        "modality": (
            agent.modality.value
            if hasattr(agent.modality, "value")
            else (agent.modality or "voice")
        ),
        "avatar": agent.avatar or "neutral",
        "widget_title": agent.widget_title,
        "widget_description": agent.widget_description,
        "widget_primary_color": agent.widget_primary_color or "#0D7377",
        "widget_listening_message": agent.widget_listening_message or "Agent is listening…",
        "participant_id_mode": agent.participant_id_mode.value
            if hasattr(agent.participant_id_mode, "value")
            else agent.participant_id_mode,
        "interview_mode": _interview_mode,
        # Effective progress flag: only true when the bar can actually advance
        # (structured, and not a voice-to-voice pipeline that can't strip the
        # hidden marker). Keeps stale V2V configs from rendering a dead bar.
        "widget_show_progress": bool(
            agent.widget_show_progress
            and _interview_mode == "structured"
            and _pipeline_type != "voice_to_voice"
        ),
        # Total main questions, so the participant UI can render the bar
        # without ever seeing the guide contents.
        "question_count": len((agent.interview_guide or {}).get("questions", []))
            if _interview_mode == "structured"
            else 0,
        "welcome_message": agent.welcome_message,
        "language": agent.language,
    }


# ── Health Check ─────────────────────────────────────────────
@app.get("/api/live", tags=["system"])
async def liveness_check():
    """Process-level liveness probe that does not touch external services."""
    return {"live": True, "service": settings.app_name}


@app.get("/api/health", tags=["system"])
async def health_check(
    db: AsyncSession = Depends(get_db),
    redis=Depends(get_redis),
):
    """
    Verify that the API, database, and Redis are all reachable.
    Returns service-level status for each dependency.
    """
    status: dict[str, str] = {"api": "ok"}

    # Check the configured database without returning exception details to clients.
    try:
        await db.execute(text("SELECT 1"))
        status["database"] = "ok"
    except Exception:
        status["database"] = "error"

    # Check Redis
    try:
        await redis.ping()
        status["redis"] = "ok"
    except Exception:
        status["redis"] = "error"

    healthy = all(v == "ok" for v in status.values())
    return JSONResponse(
        status_code=200 if healthy else 503,
        content={"healthy": healthy, "services": status},
    )
