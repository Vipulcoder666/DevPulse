import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import activity_reports, analytics, auth, repositories, sync_settings
from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.logging import configure_logging
from app.database.mongodb import mongo_manager
from app.middleware.rate_limit import RateLimitMiddleware
from app.scheduler.sync_scheduler import start_scheduler, stop_scheduler

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s backend (env=%s)", settings.app_name, settings.app_env)
    if settings.app_env != "test":
        try:
            mongo_manager.connect()
        except Exception as exc:
            logger.warning("Initial MongoDB connection failed: %s", exc)
        start_scheduler()
    yield
    stop_scheduler()
    if settings.app_env != "test":
        mongo_manager.close()
    logger.info("Stopped %s backend", settings.app_name)


def create_app() -> FastAPI:
    app = FastAPI(
        title="DevPulse API",
        description="Developer Productivity & GitHub Analytics Platform API",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept"],
    )
    app.add_middleware(RateLimitMiddleware)

    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                },
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={
                "success": False,
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Invalid request parameters.",
                    "details": exc.errors(),
                },
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.exception("Unhandled server error on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": {
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected error occurred. Please try again later.",
                },
            },
        )

    @app.get("/health", tags=["Health"])
    def health_check():
        from app.utils.helpers import utc_now

        db_ok = mongo_manager.ping() if settings.app_env != "test" else True
        return {
            "status": "healthy" if db_ok else "degraded",
            "database": "connected" if db_ok else "unavailable",
            "service": settings.app_name,
            "version": app.version,
            "timestamp": utc_now().isoformat(),
        }

    api_prefix = "/api/v1"
    app.include_router(auth.router, prefix=api_prefix)
    app.include_router(analytics.router, prefix=api_prefix)
    app.include_router(repositories.router, prefix=api_prefix)
    app.include_router(activity_reports.router, prefix=api_prefix)
    app.include_router(sync_settings.router, prefix=api_prefix)

    return app


app = create_app()
