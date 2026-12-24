from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api.routes.profile import router as profile_router
from app.api.routes.applications import router as applications_router
from app.api.routes.opportunities import router as opportunities_router
from app.api.routes.search_prompts import router as search_prompts_router
from app.api.routes.research import router as research_router
from app.api.routes.providers import router as providers_router
from app.api.routes.data_safety import router as data_safety_router
from app.api.routes.master_knowledge import router as master_knowledge_router
from app.api.routes.privacy import router as privacy_router
from app.api.routes.job_evaluation import router as job_evaluation_router
from app.api.routes.cv_optimization import router as cv_optimization_router
from app.api.routes.ai_usage import router as ai_usage_router
from app.api.routes.ikigai import router as ikigai_router
from app.api.routes.assistant import router as assistant_router
from app.api.routes.settings import router as settings_router
from app.db.base import Base
from app.db.session import engine
from app.db.migrations import ensure_job_rating_columns, ensure_profile_signal_columns, ensure_application_follow_up_columns, ensure_cv_optimization_columns, ensure_ai_usage_table, ensure_assistant_conversation_columns
from app import models  # noqa: F401


LOCAL_FRONTEND_ORIGINS = {"http://127.0.0.1:3000", "http://localhost:3000"}


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_profile_signal_columns(engine)
    ensure_job_rating_columns(engine)
    ensure_application_follow_up_columns(engine)
    ensure_cv_optimization_columns(engine)
    ensure_ai_usage_table(engine)
    ensure_assistant_conversation_columns(engine)
    yield


app = FastAPI(
    title="Career Management API",
    description="Lokale API für das AI Career Management Dashboard.",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(profile_router, prefix="/api")
app.include_router(applications_router, prefix="/api")
app.include_router(opportunities_router, prefix="/api")
app.include_router(search_prompts_router, prefix="/api")
app.include_router(research_router, prefix="/api")
app.include_router(providers_router, prefix="/api")
app.include_router(data_safety_router, prefix="/api")
app.include_router(master_knowledge_router, prefix="/api")
app.include_router(privacy_router, prefix="/api")
app.include_router(job_evaluation_router, prefix="/api")
app.include_router(cv_optimization_router, prefix="/api")
app.include_router(ai_usage_router, prefix="/api")
app.include_router(ikigai_router, prefix="/api")
app.include_router(assistant_router, prefix="/api")
app.include_router(settings_router, prefix="/api")

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["127.0.0.1", "localhost", "[::1]", "testserver"],
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(LOCAL_FRONTEND_ORIGINS),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Accept"],
)


@app.middleware("http")
async def protect_local_api(request: Request, call_next):
    if request.url.path.startswith("/api"):
        origin = request.headers.get("origin")
        fetch_site = request.headers.get("sec-fetch-site")
        if origin and origin not in LOCAL_FRONTEND_ORIGINS:
            return JSONResponse(status_code=403, content={"detail": "Nicht erlaubter Browser-Ursprung."})
        if fetch_site == "cross-site":
            return JSONResponse(status_code=403, content={"detail": "Cross-Site-Anfrage blockiert."})
    return await call_next(request)


@app.get("/api/health", tags=["System"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "career-management-api"}
