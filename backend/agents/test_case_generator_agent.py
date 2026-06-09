from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from schemas.models import CodeAnalysis, GuardCondition, TestCase, TestCaseGeneration, TestCaseType
from services.json_utils import extract_first_json_object
from services.llm_service import LLMService
from services.prompt_service import test_case_prompt

logger = logging.getLogger(__name__)


class TestCaseGeneratorAgent:
    def __init__(self, llm_service: LLMService, timeout_seconds: int) -> None:
        self._llm_service = llm_service
        self._timeout_seconds = timeout_seconds

    async def run(self, analysis: CodeAnalysis) -> TestCaseGeneration:
        if self._llm_service.enabled:
            try:
                llm_text = await self._llm_service.complete_text(
                    test_case_prompt(analysis.model_dump_json()),
                    timeout_seconds=self._timeout_seconds,
                )
                payload = extract_first_json_object(llm_text)
                return TestCaseGeneration.model_validate(payload)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Test case agent fallback to heuristic mode: %s", exc)

        return self._heuristic_cases(analysis)

    def _heuristic_cases(self, analysis: CodeAnalysis) -> TestCaseGeneration:
        target_name = analysis.functions[0] if analysis.functions else "target_function"
        sample_values = {
            param: self._sample_value_for_parameter(
                param,
                target_name,
                index,
                len(analysis.parameters),
            )
            for index, param in enumerate(analysis.parameters)
        }
        guard_boundary = self._build_guard_boundary_input(analysis, sample_values)
        edge_input = {param: self._edge_value_for_parameter(param) for param in analysis.parameters}
        if guard_boundary is not None:
            edge_input = guard_boundary.copy()

        boundary_input = {param: self._boundary_value_for_parameter(param) for param in analysis.parameters}
        if guard_boundary is not None:
            boundary_input = guard_boundary

        cases: list[TestCase] = [
            TestCase(
                name=f"{target_name}_happy_path",
                type=TestCaseType.HAPPY,
                input=sample_values,
                expected={"kind": "value", "value": "non_error_result"},
            ),
            TestCase(
                name=f"{target_name}_edge_empty_values",
                type=TestCaseType.EDGE,
                input=edge_input,
                expected={"kind": "value", "value": "handled_empty_input"},
            ),
            TestCase(
                name=f"{target_name}_boundary_zero",
                type=TestCaseType.BOUNDARY,
                input=boundary_input,
                expected={"kind": "value", "value": "handled_boundary"},
            ),
            TestCase(
                name=f"{target_name}_negative_invalid_types",
                type=TestCaseType.NEGATIVE,
                input={param: None for param in analysis.parameters},
                expected={"kind": "exception", "exception": "Exception"},
            ),
        ]

        violation_case = self._build_guard_violation_case(analysis, target_name, sample_values)
        if violation_case is not None:
            cases.append(violation_case)
        elif analysis.exceptions:
            cases.append(
                TestCase(
                    name=f"{target_name}_error_path",
                    type=TestCaseType.ERROR,
                    input={param: None for param in analysis.parameters},
                    expected={"kind": "exception", "exception": "Exception"},
                )
            )

        return TestCaseGeneration(testCases=cases)

    def _build_guard_violation_case(
        self,
        analysis: CodeAnalysis,
        target_name: str,
        sample_values: dict[str, object],
    ) -> TestCase | None:
        for guard in analysis.guardConditions:
            if not guard.raises:
                continue

            invalid_input = self._violation_input_for_guard(guard, sample_values)
            if invalid_input is None:
                continue

            return TestCase(
                name=f"{target_name}_error_{guard.parameter}_{self._operator_label(guard.operator)}",
                type=TestCaseType.ERROR,
                input=invalid_input,
                expected={"kind": "exception", "exception": guard.exception or "Exception"},
            )

        return None

    def _build_guard_boundary_input(
        self,
        analysis: CodeAnalysis,
        sample_values: dict[str, object],
    ) -> dict[str, object] | None:
        for guard in analysis.guardConditions:
            if not guard.raises:
                continue

            boundary = sample_values.copy()
            right_value = self._resolve_guard_right_value(guard, sample_values)
            if right_value is None:
                continue

            if guard.operator in (">", "<", "==", "!="):
                boundary[guard.parameter] = right_value
                return boundary

            if guard.operator in (">=", "<=") and isinstance(right_value, (int, float)):
                # Choose a value one step away from the invalid threshold.
                boundary[guard.parameter] = right_value - 1 if guard.operator == ">=" else right_value + 1
                return boundary

        return None

    def _violation_input_for_guard(
        self,
        guard: GuardCondition,
        sample_values: dict[str, object],
    ) -> dict[str, object] | None:
        invalid_input = sample_values.copy()
        right_value = self._resolve_guard_right_value(guard, sample_values)
        if right_value is None:
            return None

        if isinstance(right_value, bool):
            step_up = True
            step_down = False
        elif isinstance(right_value, (int, float)):
            step_up = right_value + 1
            step_down = right_value - 1
        else:
            return None

        if guard.operator in (">", ">="):
            invalid_input[guard.parameter] = step_up if guard.operator == ">" else right_value
        elif guard.operator in ("<", "<="):
            invalid_input[guard.parameter] = step_down if guard.operator == "<" else right_value
        elif guard.operator == "==":
            invalid_input[guard.parameter] = right_value
        elif guard.operator == "!=":
            invalid_input[guard.parameter] = right_value
        else:
            return None

        return invalid_input

    def _resolve_guard_right_value(
        self,
        guard: GuardCondition,
        sample_values: dict[str, object],
    ) -> object | None:
        if guard.otherParameter is not None:
            return sample_values.get(guard.otherParameter)
        return guard.value

    def _operator_label(self, operator: str) -> str:
        return {
            ">": "gt",
            ">=": "gte",
            "<": "lt",
            "<=": "lte",
            "==": "eq",
            "!=": "neq",
        }.get(operator, "guard")

    def _sample_value_for_parameter(
        self,
        parameter_name: str,
        function_name: str,
        parameter_index: int,
        parameter_count: int,
    ) -> object:
        normalized = parameter_name.lower()
        function_normalized = function_name.lower()

        if any(token in normalized for token in ("year", "date", "time")):
            current_year = datetime.now(timezone.utc).year
            if "birth" in normalized or "dob" in normalized:
                return current_year - 30
            return current_year

        if any(token in normalized for token in ("name", "title", "text", "str", "message", "email")):
            return "Alice"

        if any(token in normalized for token in ("flag", "is_", "has_", "should", "allow")) or function_normalized.startswith("is_"):
            return True

        if any(token in normalized for token in ("list", "items", "array", "arr", "values", "records", "data")):
            return [1, 2, 3]

        if any(token in normalized for token in ("count", "num", "total", "size", "length", "age", "index", "idx", "n", "x", "y")):
            return self._numeric_happy_value(function_normalized, parameter_index, parameter_count)

        return self._numeric_happy_value(function_normalized, parameter_index, parameter_count)

    def _numeric_happy_value(self, function_name: str, parameter_index: int, parameter_count: int) -> int:
        if function_name.startswith(("add", "sum", "total")):
            return 2 + parameter_index

        if function_name.startswith(("sub", "subtract", "diff")):
            return 5 if parameter_index == 0 else 2

        if function_name.startswith(("mul", "multiply", "product")):
            return 2 + parameter_index

        if function_name.startswith(("div", "divide", "ratio")):
            return 8 if parameter_index == 0 else 2

        # Vary generic numeric inputs so multi-parameter functions do not repeat constant 1 values.
        base = 2
        if parameter_count == 1:
            return base
        return base + parameter_index

    def _edge_value_for_parameter(self, parameter_name: str) -> object:
        normalized = parameter_name.lower()

        if any(token in normalized for token in ("name", "text", "str", "message", "email")):
            return ""

        if any(token in normalized for token in ("list", "items", "array", "arr", "values", "records", "data")):
            return []

        if any(token in normalized for token in ("year", "count", "num", "total", "size", "length", "age", "index", "idx", "n", "x", "y")):
            return 0

        return ""

    def _boundary_value_for_parameter(self, parameter_name: str) -> object:
        normalized = parameter_name.lower()

        if any(token in normalized for token in ("year", "count", "num", "total", "size", "length", "age", "index", "idx", "n", "x", "y")):
            return 0

        if any(token in normalized for token in ("list", "items", "array", "arr", "values", "records", "data")):
            return []

        if any(token in normalized for token in ("name", "text", "str", "message", "email")):
            return ""

        return 0