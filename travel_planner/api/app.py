from __future__ import annotations

import logging
import time
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from travel_planner import __version__
from travel_planner.api.pdf import (
    build_export_filename,
    render_plan_pdf,
    today_utc,
)
from travel_planner.api.schemas import (
    ErrorDetail,
    ErrorResponse,
    HealthResponse,
    PlanRequest,
    PlanResponse,
    TripSummaryResponse,
    ValidationDetail,
)
from travel_planner.api.service import PlanningService
from travel_planner.config import AppConfig, load_config

logger = logging.getLogger("travel_planner.api")

_WEB_DIR = Path(__file__).resolve().parent.parent / "web"
_UI_CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; "
    "img-src 'self' data:; connect-src 'self'; font-src 'self'; "
    "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
)

_DESCRIPTION = (
    "Synchronous HTTP interface for the AI Travel Planner. Submit a trip request "
    "to receive a complete generated plan or only the structured trip summary. "
    "The service reuses the existing planner logic and degrades to offline mock "
    "data and a template itinerary when live providers or the local LLM are "
    "unavailable. Fallback reasons are returned in `warnings`."
)


def create_app(config: AppConfig | None = None) -> FastAPI:
    app_config = config or load_config()
    service = PlanningService(app_config)

    app = FastAPI(
        title="Travel Planner API",
        version=__version__,
        description=_DESCRIPTION,
        openapi_tags=[
            {"name": "Planning", "description": "Trip planning operations"},
            {"name": "Health", "description": "Service readiness"},
        ],
    )

    if app_config.api_cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=app_config.api_cors_origins,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    @app.middleware("http")
    async def ui_security_headers(request: Request, call_next):
        response = await call_next(request)
        path = request.url.path
        if path == "/" or path.startswith("/assets/"):
            response.headers["Content-Security-Policy"] = _UI_CSP
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["Referrer-Policy"] = "no-referrer"
            response.headers["Cache-Control"] = "no-cache"
        return response

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        started = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - started) * 1000.0
        logger.info(
            "%s %s -> %d in %.0f ms",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = []
        for error in exc.errors():
            location = [
                str(part)
                for part in error.get("loc", ())
                if part not in ("body", "query", "path")
            ]
            field = ".".join(location)
            if not field or field.isdigit():
                field = "body"
            details.append(
                ValidationDetail(
                    field=field,
                    message=error.get("msg", "invalid value"),
                )
            )
        payload = ErrorResponse(
            error=ErrorDetail(
                code="validation_error",
                message="Request validation failed",
                details=details,
            )
        )
        return JSONResponse(status_code=422, content=payload.model_dump(mode="json"))

    @app.exception_handler(404)
    async def not_found_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        payload = ErrorResponse(
            error=ErrorDetail(code="not_found", message="Resource not found")
        )
        return JSONResponse(status_code=404, content=payload.model_dump(mode="json"))

    @app.exception_handler(Exception)
    async def unhandled_error_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception("unhandled request failure")
        payload = ErrorResponse(
            error=ErrorDetail(
                code="planning_failed",
                message="The plan could not be generated",
            )
        )
        return JSONResponse(status_code=500, content=payload.model_dump(mode="json"))

    app.mount(
        "/assets",
        StaticFiles(directory=_WEB_DIR / "assets"),
        name="assets",
    )

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(_WEB_DIR / "index.html", media_type="text/html")

    @app.get("/health", response_model=HealthResponse, tags=["Health"])
    def health() -> HealthResponse:
        return HealthResponse(status="ok", version=__version__)

    @app.post(
        "/api/v1/plans",
        response_model=PlanResponse,
        tags=["Planning"],
        summary="Create a complete plan with itinerary",
    )
    def create_plan(payload: PlanRequest) -> PlanResponse:
        return service.build_plan(payload)

    @app.post(
        "/api/v1/trip-summary",
        response_model=TripSummaryResponse,
        tags=["Planning"],
        summary="Create structured trip facts without an itinerary",
    )
    def create_trip_summary(payload: PlanRequest) -> TripSummaryResponse:
        return service.build_summary(payload)

    @app.post(
        "/api/v1/plans/pdf",
        tags=["Planning"],
        summary="Render a prepared plan as a PDF",
        response_class=Response,
        responses={
            200: {
                "content": {"application/pdf": {}},
                "description": "A PDF document containing the prepared plan.",
            }
        },
    )
    def export_plan(payload: PlanResponse) -> Response:
        started = time.perf_counter()
        try:
            export_date = today_utc()
            content = render_plan_pdf(payload, export_date=export_date)
            filename = build_export_filename(
                payload.trip.destination.name, export_date
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "POST /api/v1/plans/pdf failed: %s", type(exc).__name__
            )
            error_payload = ErrorResponse(
                error=ErrorDetail(
                    code="export_failed",
                    message="The PDF could not be created",
                )
            )
            return JSONResponse(
                status_code=500,
                content=error_payload.model_dump(mode="json"),
            )

        duration_ms = (time.perf_counter() - started) * 1000.0
        logger.info("POST /api/v1/plans/pdf -> 200 in %.0f ms", duration_ms)
        return Response(
            content=content,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="{filename}"'
                )
            },
        )

    app.state.planning_service = service
    return app


app = create_app()
