from __future__ import annotations

from copy import deepcopy

from schemas.models import CodeAnalysis, TestCase, TestCaseType


class TestValidationAgent:
    async def run(self, analysis: CodeAnalysis, test_cases: list[TestCase]) -> list[TestCase]:
        validated_cases: list[TestCase] = []
        seen_names: set[str] = set()

        for case in test_cases:
            normalized_name = case.name.strip() or f"generated_{len(validated_cases) + 1}"
            if normalized_name in seen_names:
                normalized_name = f"{normalized_name}_{len(validated_cases) + 1}"

            normalized_input = self._normalized_input(analysis, case)
            normalized_expected = self._normalized_expected(case)

            validated_cases.append(
                TestCase(
                    name=normalized_name,
                    type=case.type,
                    input=normalized_input,
                    expected=normalized_expected,
                )
            )
            seen_names.add(normalized_name)

        if not validated_cases:
            validated_cases.append(
                TestCase(
                    name="generated_happy_path",
                    type=TestCaseType.HAPPY,
                    input={param: self._default_value_for_parameter(param) for param in analysis.parameters},
                    expected={"kind": "value", "value": "non_error_result"},
                )
            )

        return validated_cases

    def _normalized_input(self, analysis: CodeAnalysis, case: TestCase) -> dict[str, object]:
        # Keep argument order aligned with function signature extracted by the analysis agent.
        normalized: dict[str, object] = {}

        for parameter in analysis.parameters:
            if parameter in case.input:
                normalized[parameter] = deepcopy(case.input[parameter])
            else:
                normalized[parameter] = self._default_value_for_parameter(parameter)

        for key, value in case.input.items():
            if key not in normalized:
                normalized[key] = deepcopy(value)

        return normalized

    def _normalized_expected(self, case: TestCase) -> dict[str, object]:
        expected = deepcopy(case.expected)
        expected_kind = expected.get("kind")

        if expected_kind == "exception":
            exception_name = expected.get("exception")
            if not isinstance(exception_name, str) or not exception_name:
                expected["exception"] = "Exception"
            return expected

        if expected_kind != "value":
            return {"kind": "value", "value": "non_error_result"}

        if "value" not in expected:
            expected["value"] = "non_error_result"
        return expected

    def _default_value_for_parameter(self, parameter_name: str) -> object:
        normalized = parameter_name.lower()
        if any(token in normalized for token in ("name", "text", "title", "message", "email")):
            return ""
        if any(token in normalized for token in ("list", "items", "array", "values", "records", "data")):
            return []
        return 0
