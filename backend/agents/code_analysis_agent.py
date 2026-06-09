from __future__ import annotations

import ast
import json
import logging
import re

from pydantic import ValidationError

from schemas.models import CodeAnalysis, GuardCondition
from services.json_utils import extract_first_json_object
from services.llm_service import LLMService
from services.prompt_service import analysis_prompt

logger = logging.getLogger(__name__)


class CodeAnalysisAgent:
    def __init__(self, llm_service: LLMService, timeout_seconds: int) -> None:
        self._llm_service = llm_service
        self._timeout_seconds = timeout_seconds

    async def run(self, code: str) -> CodeAnalysis:
        if self._llm_service.enabled:
            try:
                llm_text = await self._llm_service.complete_text(
                    analysis_prompt(code), timeout_seconds=self._timeout_seconds
                )
                payload = extract_first_json_object(llm_text)
                return CodeAnalysis.model_validate(payload)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Analysis agent fallback to heuristic mode: %s", exc)

        return self._heuristic_analysis(code)

    def _heuristic_analysis(self, code: str) -> CodeAnalysis:
        return_expression = self._extract_return_expression(code)

        python_functions = re.findall(r"^\s*def\s+([A-Za-z_]\w*)\s*\(([^)]*)\)", code, re.MULTILINE)
        js_functions = re.findall(
            r"(?:function\s+([A-Za-z_]\w*)\s*\(([^)]*)\)|const\s+([A-Za-z_]\w*)\s*=\s*\(([^)]*)\)\s*=>)",
            code,
            re.MULTILINE,
        )

        functions: list[str] = [name for name, _params in python_functions if name]
        parameters: list[str] = []

        for _name, params in python_functions:
            parameters.extend([p.strip().split(":")[0] for p in params.split(",") if p.strip()])

        for group in js_functions:
            func_name = group[0] or group[2]
            params = group[1] or group[3]
            if func_name:
                functions.append(func_name)
            parameters.extend([p.strip() for p in params.split(",") if p.strip()])

        classes = re.findall(r"^\s*class\s+([A-Za-z_]\w*)", code, re.MULTILINE)
        exceptions = []
        if re.search(r"\braise\b", code):
            exceptions.append("raise")
        if re.search(r"\bthrow\b", code):
            exceptions.append("throw")

        dependencies = re.findall(
            r"^\s*(?:import\s+([\w\.]+)|from\s+([\w\.]+)\s+import|const\s+\w+\s*=\s*require\(['\"]([^'\"]+)['\"]\)|import\s+.*?\s+from\s+['\"]([^'\"]+)['\"])",
            code,
            re.MULTILINE,
        )

        dep_values: list[str] = []
        for dep_tuple in dependencies:
            dep_values.extend([value for value in dep_tuple if value])

        guard_conditions = self._extract_guard_conditions(code, parameters)

        unique_parameters = self._dedupe_preserve_order(parameters)
        unique_functions = self._dedupe_preserve_order(functions)
        unique_classes = self._dedupe_preserve_order(classes)
        unique_exceptions = sorted(set(exceptions))
        unique_deps = sorted(set(dep_values))

        return CodeAnalysis(
            functions=unique_functions,
            classes=unique_classes,
            parameters=unique_parameters,
            returnType="unknown",
            returnExpression=return_expression,
            guardConditions=guard_conditions,
            exceptions=unique_exceptions,
            dependencies=unique_deps,
        )

    def _extract_guard_conditions(self, code: str, parameters: list[str]) -> list[GuardCondition]:
        parameter_set = set(parameters)

        try:
            parsed = ast.parse(code)
        except SyntaxError:
            return []

        conditions: list[GuardCondition] = []
        supported_ops: tuple[type[ast.cmpop], ...] = (ast.Gt, ast.GtE, ast.Lt, ast.LtE, ast.Eq, ast.NotEq)

        for node in ast.walk(parsed):
            if not isinstance(node, ast.If):
                continue
            if not isinstance(node.test, ast.Compare):
                continue
            if len(node.test.ops) != 1 or len(node.test.comparators) != 1:
                continue

            left = node.test.left
            right = node.test.comparators[0]
            op = node.test.ops[0]

            if not isinstance(op, supported_ops):
                continue

            left_name = left.id if isinstance(left, ast.Name) else None
            right_name = right.id if isinstance(right, ast.Name) else None

            if left_name not in parameter_set:
                continue

            right_value: object | None = None
            if isinstance(right, ast.Constant):
                right_value = right.value
            elif right_name is None:
                continue

            exception_name = self._extract_exception_name(node.body)

            conditions.append(
                GuardCondition(
                    parameter=left_name,
                    operator=self._operator_token(op),
                    otherParameter=right_name,
                    value=right_value,
                    raises=exception_name is not None,
                    exception=exception_name or "Exception",
                )
            )

        return conditions

    def _extract_exception_name(self, if_body: list[ast.stmt]) -> str | None:
        for statement in if_body:
            if isinstance(statement, ast.Raise):
                if isinstance(statement.exc, ast.Call):
                    func = statement.exc.func
                    if isinstance(func, ast.Name):
                        return func.id
                    if isinstance(func, ast.Attribute):
                        return func.attr
                if isinstance(statement.exc, ast.Name):
                    return statement.exc.id
                return "Exception"
        return None

    def _operator_token(self, operator: ast.cmpop) -> str:
        if isinstance(operator, ast.Gt):
            return ">"
        if isinstance(operator, ast.GtE):
            return ">="
        if isinstance(operator, ast.Lt):
            return "<"
        if isinstance(operator, ast.LtE):
            return "<="
        if isinstance(operator, ast.Eq):
            return "=="
        if isinstance(operator, ast.NotEq):
            return "!="
        return "unknown"

    def _dedupe_preserve_order(self, values: list[str]) -> list[str]:
        ordered: list[str] = []
        seen: set[str] = set()
        for value in values:
            if value in seen:
                continue
            seen.add(value)
            ordered.append(value)
        return ordered

    def _extract_return_expression(self, code: str) -> str:
        python_return = re.search(r"^\s*return\s+(.+)$", code, re.MULTILINE)
        if python_return:
            return python_return.group(1).strip()

        js_return = re.search(r"return\s+([^;\n]+)", code)
        if js_return:
            return js_return.group(1).strip()

        return ""