from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class Framework(str, Enum):
    PYTEST = "pytest"
    JEST = "jest"


class TestCaseType(str, Enum):
    HAPPY = "happy"
    EDGE = "edge"
    BOUNDARY = "boundary"
    NEGATIVE = "negative"
    ERROR = "error"


class GuardCondition(BaseModel):
    parameter: str
    operator: str
    otherParameter: str | None = None
    value: Any | None = None
    raises: bool = False
    exception: str = "Exception"


class CodeAnalysis(BaseModel):
    functions: list[str] = Field(default_factory=list)
    classes: list[str] = Field(default_factory=list)
    parameters: list[str] = Field(default_factory=list)
    returnType: str = "unknown"
    returnExpression: str = ""
    guardConditions: list[GuardCondition] = Field(default_factory=list)
    exceptions: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)


class TestCase(BaseModel):
    name: str
    type: TestCaseType
    input: dict[str, Any] = Field(default_factory=dict)
    expected: dict[str, Any] = Field(default_factory=dict)


class TestCaseGeneration(BaseModel):
    testCases: list[TestCase] = Field(default_factory=list)


class GenerationRequest(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    code: str
    framework: Framework
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class GenerationResult(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    analysis: CodeAnalysis
    test_cases: list[TestCase] = Field(default_factory=list)
    generated_tests: str
    status: str = "completed"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))