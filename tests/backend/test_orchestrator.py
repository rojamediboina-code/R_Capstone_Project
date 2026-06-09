from __future__ import annotations

import pytest

from agents.assertion_agent import AssertionAgent
from agents.code_analysis_agent import CodeAnalysisAgent
from agents.test_case_generator_agent import TestCaseGeneratorAgent
from agents.test_validation_agent import TestValidationAgent
from agents.test_writer_agent import TestWriterAgent
from core.config import get_settings
from orchestrator.orchestrator_service import OrchestratorAgent
from schemas.models import CodeAnalysis, Framework, GuardCondition, TestCase, TestCaseType
from services.llm_service import LLMService


@pytest.mark.asyncio
async def test_orchestrator_generates_pipeline_result() -> None:
    settings = get_settings()
    llm_service = LLMService(settings)

    orchestrator = OrchestratorAgent(
        analysis_agent=CodeAnalysisAgent(llm_service=llm_service, timeout_seconds=5),
        test_case_agent=TestCaseGeneratorAgent(llm_service=llm_service, timeout_seconds=5),
        test_validation_agent=TestValidationAgent(),
        test_writer_agent=TestWriterAgent(),
        assertion_agent=AssertionAgent(),
    )

    source = "def add(a, b):\n    return a + b\n"

    result = await orchestrator.generate_tests(source, framework=Framework.PYTEST)

    assert result.analysis.functions
    assert result.test_cases
    assert "def test_" in result.generated_tests
    assert "# Auto-generated tests (self-contained file)." in result.generated_tests
    assert "from module_under_test import" not in result.generated_tests
    assert "sys.path.insert(0, str(_BACKEND_DIR))" in result.generated_tests
    assert "def _resolve_target_callable():" in result.generated_tests
    assert "_invoke_target(" in result.generated_tests
    assert "if __name__ == '__main__':" in result.generated_tests
    assert "[generated-tests] backend path:" in result.generated_tests
    assert result.duration_ms >= 0
    assert result.graph_path in {"standard", "error_augmented"}


@pytest.mark.asyncio
async def test_generated_pytest_keeps_future_import_before_pytest_import() -> None:
    settings = get_settings()
    llm_service = LLMService(settings)

    orchestrator = OrchestratorAgent(
        analysis_agent=CodeAnalysisAgent(llm_service=llm_service, timeout_seconds=5),
        test_case_agent=TestCaseGeneratorAgent(llm_service=llm_service, timeout_seconds=5),
        test_validation_agent=TestValidationAgent(),
        test_writer_agent=TestWriterAgent(),
        assertion_agent=AssertionAgent(),
    )

    source = "from __future__ import annotations\n\ndef add(a, b):\n    return a + b\n"

    result = await orchestrator.generate_tests(source, framework=Framework.PYTEST)

    assert "from __future__ import annotations" in result.generated_tests
    assert "import pytest" in result.generated_tests
    assert result.generated_tests.index("from __future__ import annotations") < result.generated_tests.index("import pytest")


@pytest.mark.asyncio
async def test_route_after_generate_cases_uses_error_branch_when_guards_raise() -> None:
    settings = get_settings()
    llm_service = LLMService(settings)
    orchestrator = OrchestratorAgent(
        analysis_agent=CodeAnalysisAgent(llm_service=llm_service, timeout_seconds=5),
        test_case_agent=TestCaseGeneratorAgent(llm_service=llm_service, timeout_seconds=5),
        test_validation_agent=TestValidationAgent(),
        test_writer_agent=TestWriterAgent(),
        assertion_agent=AssertionAgent(),
    )

    analysis = CodeAnalysis(
        functions=["safe_divide"],
        parameters=["x"],
        guardConditions=[
            GuardCondition(
                parameter="x",
                operator="<",
                value=0,
                raises=True,
                exception="ValueError",
            )
        ],
    )

    route = orchestrator._route_after_generate_cases(
        {
            "code": "",
            "framework": Framework.PYTEST,
            "analysis": analysis,
            "test_cases": [],
            "target_name": "safe_divide",
        }
    )

    assert route == "augment_error_cases"


@pytest.mark.asyncio
async def test_augment_error_cases_adds_error_case_when_missing() -> None:
    settings = get_settings()
    llm_service = LLMService(settings)
    orchestrator = OrchestratorAgent(
        analysis_agent=CodeAnalysisAgent(llm_service=llm_service, timeout_seconds=5),
        test_case_agent=TestCaseGeneratorAgent(llm_service=llm_service, timeout_seconds=5),
        test_validation_agent=TestValidationAgent(),
        test_writer_agent=TestWriterAgent(),
        assertion_agent=AssertionAgent(),
    )

    analysis = CodeAnalysis(
        functions=["safe_divide"],
        parameters=["x"],
        guardConditions=[
            GuardCondition(
                parameter="x",
                operator="<",
                value=0,
                raises=True,
                exception="ValueError",
            )
        ],
    )
    cases = [
        TestCase(
            name="safe_divide_happy_path",
            type=TestCaseType.HAPPY,
            input={"x": 1},
            expected={"kind": "value", "value": 1},
        )
    ]

    updated_state = await orchestrator._augment_error_cases_node(
        {
            "code": "",
            "framework": Framework.PYTEST,
            "analysis": analysis,
            "test_cases": cases,
            "target_name": "safe_divide",
        }
    )

    updated_cases = updated_state["test_cases"]
    assert len(updated_cases) == 2
    assert updated_cases[-1].type == TestCaseType.ERROR
    assert updated_cases[-1].expected["exception"] == "ValueError"


def test_pick_target_name_prefers_public_functions() -> None:
    settings = get_settings()
    llm_service = LLMService(settings)
    orchestrator = OrchestratorAgent(
        analysis_agent=CodeAnalysisAgent(llm_service=llm_service, timeout_seconds=5),
        test_case_agent=TestCaseGeneratorAgent(llm_service=llm_service, timeout_seconds=5),
        test_validation_agent=TestValidationAgent(),
        test_writer_agent=TestWriterAgent(),
        assertion_agent=AssertionAgent(),
    )

    analysis = CodeAnalysis(functions=["__init__", "_private_helper", "run"])
    assert orchestrator._pick_target_name(analysis) == "run"