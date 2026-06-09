from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from schemas.models import CodeAnalysis, Framework, TestCase


class AnalyzeRequest(BaseModel):
    code: str = Field(min_length=1)


class GenerateTestsRequest(BaseModel):
    code: str = Field(min_length=1)
    framework: Framework


class ErrorPayload(BaseModel):
    code: str
    message: str


class AnalyzeResponse(BaseModel):
    success: bool = True
    requestId: str
    analysis: CodeAnalysis


class GenerateTestsResponse(BaseModel):
    success: bool = True
    requestId: str
    analysis: CodeAnalysis
    testCases: list[TestCase]
    generatedTests: str
    durationMs: float
    graphPath: str


class ErrorResponse(BaseModel):
    success: bool = False
    requestId: str
    error: ErrorPayload


class HealthResponse(BaseModel):
    success: bool = True
    status: str = "ok"
    metadata: dict[str, Any] = Field(default_factory=dict)