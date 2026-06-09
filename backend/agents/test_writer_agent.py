from __future__ import annotations

import ast

from schemas.models import CodeAnalysis, Framework, TestCase


class TestWriterAgent:
    async def run(
        self,
        framework: Framework,
        target_name: str,
        source_code: str,
        analysis: CodeAnalysis,
        test_cases: list[TestCase],
    ) -> str:
        if framework == Framework.PYTEST:
            return self._write_pytest(target_name, source_code, analysis, test_cases)
        return self._write_jest(target_name, analysis, test_cases)

    def _write_pytest(
        self,
        target_name: str,
        source_code: str,
        analysis: CodeAnalysis,
        test_cases: list[TestCase],
    ) -> str:
        normalized_source = source_code.strip()
        source_lines = normalized_source.splitlines() if normalized_source else []
        future_import_lines = [line for line in source_lines if line.strip().startswith("from __future__ import ")]
        source_without_future = [line for line in source_lines if line not in future_import_lines]

        lines: list[str] = [
            "# Auto-generated tests (self-contained file).",
            "# Source-under-test is embedded below.",
            "",
        ]

        if future_import_lines:
            lines.extend(future_import_lines)
            lines.append("")

        lines.extend(
            [
                "import sys",
                "import inspect",
                "from pathlib import Path",
                "",
                "_ROOT_DIR = Path(__file__).resolve().parents[2]",
                "_BACKEND_DIR = _ROOT_DIR / 'backend'",
                "if str(_BACKEND_DIR) not in sys.path:",
                "    sys.path.insert(0, str(_BACKEND_DIR))",
                "",
            ]
        )

        if source_without_future:
            lines.extend(source_without_future)
            lines.append("")

        lines.extend(
            [
                "if 'test_case_prompt' in globals():",
                "    test_case_prompt.__test__ = False",
                "for _name, _value in list(globals().items()):",
                "    if _name.startswith('Test') and isinstance(_value, type):",
                "        _value.__test__ = False",
                "",
            ]
        )

        lines.extend(
            [
                "import pytest",
                "",
                f"_TARGET_NAME = {target_name!r}",
                "",
                "def _resolve_target_callable():",
                "    direct = globals().get(_TARGET_NAME)",
                "    if callable(direct):",
                "        direct_module = getattr(direct, '__module__', '__main__')",
                "        if direct_module in {'__main__', '__mp_main__'}:",
                "            return direct",
                "",
                "    module_name = __name__",
                "",
                "    for value in globals().values():",
                "        if not isinstance(value, type):",
                "            continue",
                "        class_module = getattr(value, '__module__', module_name)",
                "        if class_module not in {module_name, '__main__', '__mp_main__'}:",
                "            continue",
                "        if not hasattr(value, _TARGET_NAME):",
                "            continue",
                "        if _TARGET_NAME == '__init__':",
                "            return value",
                "        try:",
                "            instance = value()",
                "        except Exception:",
                "            continue",
                "        candidate = getattr(instance, _TARGET_NAME)",
                "        if callable(candidate):",
                "            return candidate",
                "",
                "    if callable(direct):",
                "        return direct",
                "",
                "    raise NameError(f'Target callable not found: {_TARGET_NAME}')",
                "",
                "def _invoke_target(*args):",
                "    target_callable = _resolve_target_callable()",
                "    if isinstance(target_callable, type) and _TARGET_NAME == '__init__':",
                "        signature = inspect.signature(target_callable)",
                "        positional_params = [",
                "            parameter",
                "            for parameter in signature.parameters.values()",
                "            if parameter.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)",
                "        ]",
                "        required_count = sum(1 for parameter in positional_params if parameter.default is inspect._empty)",
                "        has_varargs = any(",
                "            parameter.kind == inspect.Parameter.VAR_POSITIONAL",
                "            for parameter in signature.parameters.values()",
                "        )",
                "        if has_varargs:",
                "            constructor_args = args",
                "        else:",
                "            constructor_args = args[: len(positional_params)]",
                "        if len(constructor_args) < required_count:",
                "            raise TypeError(f'Insufficient arguments for constructor {_TARGET_NAME}')",
                "        return target_callable(*constructor_args)",
                "    try:",
                "        return target_callable(*args)",
                "    except TypeError:",
                "        if args:",
                "            return target_callable(*args[1:])",
                "        raise",
                "",
            ]
        )

        for case in test_cases:
            args = ", ".join([repr(v) for v in case.input.values()])
            expected_value = self._infer_expected_value(analysis.returnExpression, case.input, case.expected)
            exception_name = self._exception_name(case.expected)
            lines.append(f"def test_{case.name}():")
            if case.expected.get("kind") == "exception" and not (
                target_name == "__init__" and exception_name == "Exception"
            ):
                lines.append(f"    with pytest.raises({exception_name}):")
                lines.append(f"        _invoke_target({args})")
            else:
                lines.append(f"    result = _invoke_target({args})")
                if expected_value is not None:
                    lines.append(f"    assert result == {repr(expected_value)}")
                else:
                    lines.append("    assert result is not None")
            lines.append("")

        lines.extend(
            [
                "if __name__ == '__main__':",
                "    print(f'[generated-tests] backend path: {_BACKEND_DIR}')",
                "    raise SystemExit(pytest.main([__file__]))",
                "",
            ]
        )

        return "\n".join(lines).strip() + "\n"

    def _write_jest(self, target_name: str, analysis: CodeAnalysis, test_cases: list[TestCase]) -> str:
        lines: list[str] = [
            "// Auto-generated tests (import-based file).",
            "// Requires module_under_test to be resolvable in runtime.",
            "",
            f"const {{ {target_name} }} = require('./module_under_test');",
            "",
        ]

        for case in test_cases:
            args = ", ".join([self._js_literal(v) for v in case.input.values()])
            expected_value = self._infer_expected_value(analysis.returnExpression, case.input, case.expected)
            exception_name = self._exception_name(case.expected)
            lines.append(f"test('{case.name}', () => {{")
            if case.expected.get("kind") == "exception":
                if exception_name != "Exception":
                    lines.append(f"  expect(() => {target_name}({args})).toThrow('{exception_name}');")
                else:
                    lines.append(f"  expect(() => {target_name}({args})).toThrow();")
            else:
                lines.append(f"  const result = {target_name}({args});")
                if expected_value is not None:
                    lines.append(f"  expect(result).toBe({self._js_literal(expected_value)});")
                else:
                    lines.append("  expect(result).toBeDefined();")
            lines.append("});")
            lines.append("")

        return "\n".join(lines).strip() + "\n"

    def _infer_expected_value(
        self,
        return_expression: str,
        input_values: dict[str, object],
        case_expected: dict[str, object],
    ) -> object | None:
        if case_expected.get("kind") == "exception" or not return_expression:
            return None

        try:
            parsed = ast.parse(return_expression, mode="eval")
            compiled_expression = compile(parsed, "<return_expression>", "eval")
            return eval(compiled_expression, {"__builtins__": {}}, dict(input_values))
        except Exception:  # noqa: BLE001
            return None

    def _exception_name(self, case_expected: dict[str, object]) -> str:
        exception_name = case_expected.get("exception")
        if isinstance(exception_name, str) and exception_name:
            return exception_name
        return "Exception"

    def _evaluate_ast(self, node: ast.AST, values: dict[str, object]) -> object:
        if isinstance(node, ast.Name):
            return values[node.id]
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            operand = self._evaluate_ast(node.operand, values)
            if isinstance(node.op, ast.Not):
                return not operand
            if isinstance(node.op, ast.USub):
                return -operand  # type: ignore[operator]
            if isinstance(node.op, ast.UAdd):
                return +operand  # type: ignore[operator]
        if isinstance(node, ast.BinOp):
            left = self._evaluate_ast(node.left, values)
            right = self._evaluate_ast(node.right, values)
            if isinstance(node.op, ast.Add):
                return left + right  # type: ignore[operator]
            if isinstance(node.op, ast.Sub):
                return left - right  # type: ignore[operator]
            if isinstance(node.op, ast.Mult):
                return left * right  # type: ignore[operator]
            if isinstance(node.op, ast.Div):
                return left / right  # type: ignore[operator]
            if isinstance(node.op, ast.Mod):
                return left % right  # type: ignore[operator]
        if isinstance(node, ast.BoolOp):
            evaluated_values = [self._evaluate_ast(value, values) for value in node.values]
            if isinstance(node.op, ast.And):
                result = True
                for item in evaluated_values:
                    result = result and bool(item)
                return result
            if isinstance(node.op, ast.Or):
                result = False
                for item in evaluated_values:
                    result = result or bool(item)
                return result
        if isinstance(node, ast.Compare):
            left = self._evaluate_ast(node.left, values)
            for operator, comparator in zip(node.ops, node.comparators, strict=False):
                right = self._evaluate_ast(comparator, values)
                if isinstance(operator, ast.Eq) and not left == right:
                    return False
                if isinstance(operator, ast.NotEq) and not left != right:
                    return False
                if isinstance(operator, ast.Gt) and not left > right:  # type: ignore[operator]
                    return False
                if isinstance(operator, ast.GtE) and not left >= right:  # type: ignore[operator]
                    return False
                if isinstance(operator, ast.Lt) and not left < right:  # type: ignore[operator]
                    return False
                if isinstance(operator, ast.LtE) and not left <= right:  # type: ignore[operator]
                    return False
                left = right
            return True
        raise ValueError("Unsupported expression")

    def _js_literal(self, value: object) -> str:
        if value is None:
            return "null"
        if isinstance(value, str):
            return f"'{value}'"
        return str(value)