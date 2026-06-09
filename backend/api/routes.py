from __future__ import annotations

import logging
from pathlib import Path

from fastapi import APIRouter, Depends, Request

from core.config import Settings, get_settings
from core.errors import AppError
from orchestrator.orchestrator_service import OrchestratorAgent
from schemas.contracts import (
    AnalyzeRequest,
    AnalyzeResponse,
    ErrorPayload,
    ErrorResponse,
    GenerateTestsRequest,
    GenerateTestsResponse,
    HealthResponse,
)

router = APIRouter(prefix="/api", tags=["unit-test-creator"])
logger = logging.getLogger(__name__)
OUTPUT_RESULTS_DIR = Path(__file__).resolve().parents[2] / "tests" / "TestCases_OutputResults"


def get_orchestrator(request: Request) -> OrchestratorAgent:
    return request.app.state.orchestrator


def _persist_generated_tests(request_id: str, framework: str, generated_tests: str) -> None:
    extension = ".py" if framework == "pytest" else ".test.js"
    output_file = OUTPUT_RESULTS_DIR / f"generated_tests_{request_id}{extension}"
    OUTPUT_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    output_file.write_text(generated_tests, encoding="utf-8")


@router.get("/health", response_model=HealthResponse)
async def health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    return HealthResponse(metadata={"env": settings.app_env})


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_code(
    payload: AnalyzeRequest,
    request: Request,
    orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    settings: Settings = Depends(get_settings),
) -> AnalyzeResponse:
    code = payload.code.strip()
    if not code:
        raise AppError(code="EMPTY_INPUT", message="Source code cannot be empty.", status_code=400)
    if len(code) > settings.max_code_chars:
        raise AppError(
            code="INPUT_TOO_LARGE",
            message=f"Source code exceeds max limit of {settings.max_code_chars} chars.",
            status_code=413,
        )

    analysis = await orchestrator.analyze(code)
    return AnalyzeResponse(requestId=request.state.request_id, analysis=analysis)


@router.post("/generate-tests", response_model=GenerateTestsResponse)
async def generate_tests(
    payload: GenerateTestsRequest,
    request: Request,
    orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    settings: Settings = Depends(get_settings),
) -> GenerateTestsResponse:
    code = payload.code.strip()
    if not code:
        raise AppError(code="EMPTY_INPUT", message="Source code cannot be empty.", status_code=400)
    if len(code) > settings.max_code_chars:
        raise AppError(
            code="INPUT_TOO_LARGE",
            message=f"Source code exceeds max limit of {settings.max_code_chars} chars.",
            status_code=413,
        )

    result = await orchestrator.generate_tests(code=code, framework=payload.framework)
    logger.info(
        "Generated tests completed graph_path=%s duration_ms=%s",
        result.graph_path,
        result.duration_ms,
    )
    try:
        _persist_generated_tests(
            request_id=request.state.request_id,
            framework=payload.framework.value,
            generated_tests=result.generated_tests,
        )
    except OSError as exc:
        logger.warning("Failed to persist generated tests request_id=%s error=%s", request.state.request_id, exc)

    return GenerateTestsResponse(
        requestId=request.state.request_id,
        analysis=result.analysis,
        testCases=result.test_cases,
        generatedTests=result.generated_tests,
        durationMs=result.duration_ms,
        graphPath=result.graph_path,
    )


def build_error_response(request_id: str, code: str, message: str) -> ErrorResponse:
    return ErrorResponse(requestId=request_id, error=ErrorPayload(code=code, message=message))