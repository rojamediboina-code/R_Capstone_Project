from __future__ import annotations

import pytest

from agents.test_validation_agent import TestValidationAgent
from schemas.models import CodeAnalysis, TestCase, TestCaseType


@pytest.mark.asyncio
async def test_validation_agent_preserves_parameter_order_and_fills_defaults() -> None:
    agent = TestValidationAgent()
    analysis = CodeAnalysis(parameters=["a", "b", "name"])
    test_cases = [
        TestCase(
            name="sample",
            type=TestCaseType.HAPPY,
            input={"b": 2},
            expected={"kind": "value", "value": "ok"},
        )
    ]

    validated = await agent.run(analysis, test_cases)

    assert len(validated) == 1
    assert list(validated[0].input.keys())[:3] == ["a", "b", "name"]
    assert validated[0].input["a"] == 0
    assert validated[0].input["b"] == 2
    assert validated[0].input["name"] == ""


@pytest.mark.asyncio
async def test_validation_agent_normalizes_exception_expected() -> None:
    agent = TestValidationAgent()
    analysis = CodeAnalysis(parameters=["x"])
    test_cases = [
        TestCase(
            name="",
            type=TestCaseType.ERROR,
            input={"x": 1},
            expected={"kind": "exception"},
        )
    ]

    validated = await agent.run(analysis, test_cases)

    assert validated[0].name.startswith("generated_")
    assert validated[0].expected["kind"] == "exception"
    assert validated[0].expected["exception"] == "Exception"
