from __future__ import annotations

import logging
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from agents.assertion_agent import AssertionAgent
from agents.code_analysis_agent import CodeAnalysisAgent
from agents.test_case_generator_agent import TestCaseGeneratorAgent
from agents.test_validation_agent import TestValidationAgent
from agents.test_writer_agent import TestWriterAgent
from api.routes import build_error_response, router
from core.config import get_settings
from core.errors import AppError
from core.observability import configure_logging, request_id_var
from orchestrator.orchestrator_service import OrchestratorAgent
from services.llm_service import LLMService

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)


def _build_orchestrator() -> OrchestratorAgent:
    llm_service = LLMService(settings)
    analysis_agent = CodeAnalysisAgent(llm_service, timeout_seconds=settings.request_timeout_seconds)
    test_case_agent = TestCaseGeneratorAgent(llm_service, timeout_seconds=settings.request_timeout_seconds)
    test_validation_agent = TestValidationAgent()
    test_writer_agent = TestWriterAgent()
    assertion_agent = AssertionAgent()
    return OrchestratorAgent(
        analysis_agent=analysis_agent,
        test_case_agent=test_case_agent,
        test_validation_agent=test_validation_agent,
        test_writer_agent=test_writer_agent,
        assertion_agent=assertion_agent,
    )


app = FastAPI(title="Unit Test Creator Agent", version="0.1.0")
app.state.orchestrator = _build_orchestrator()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_context_middleware(request: Request, call_next):  # type: ignore[no-untyped-def]
    request_id = request.headers.get("x-request-id") or str(uuid4())
    request.state.request_id = request_id
    token = request_id_var.set(request_id)

    try:
        response = await call_next(request)
    finally:
        request_id_var.reset(token)

    response.headers["x-request-id"] = request_id
    return response


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    payload = build_error_response(
        request_id=request.state.request_id,
        code=exc.code,
        message=exc.message,
    )
    return JSONResponse(status_code=exc.status_code, content=payload.model_dump())


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    payload = build_error_response(
        request_id=request.state.request_id,
        code="VALIDATION_ERROR",
        message=str(exc),
    )
    return JSONResponse(status_code=422, content=payload.model_dump())


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled exception: %s", exc)
    payload = build_error_response(
        request_id=request.state.request_id,
        code="INTERNAL_ERROR",
        message="Unexpected server error.",
    )
    return JSONResponse(status_code=500, content=payload.model_dump())


app.include_router(router)