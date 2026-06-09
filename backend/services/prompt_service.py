from __future__ import annotations


def sanitize_source_code(code: str) -> str:
    # Keep source as plain text and neutralize common prompt-break markers.
    return code.replace("```", "'''").strip()


def analysis_prompt(code: str) -> str:
    return (
        "Analyze this source code for unit test generation and return JSON only with keys "
        "functions, classes, parameters, returnType, returnExpression, guardConditions, exceptions, dependencies.\n\n"
        f"Source code:\n{sanitize_source_code(code)}"
    )


def test_case_prompt(analysis_json: str) -> str:
    return (
        "Generate test cases from the code analysis and return JSON only with key testCases. "
        "Each case should include name, type, input, expected. Use guardConditions to derive constraint-based and error-path cases.\n\n"
        f"Analysis:\n{analysis_json}"
    )


def test_writer_prompt(code: str, framework: str, test_cases_json: str) -> str:
    return (
        "Write executable unit tests for the selected framework using the test cases. "
        "Return code only.\n"
        f"Framework: {framework}\n"
        f"Source code:\n{sanitize_source_code(code)}\n\n"
        f"Test cases:\n{test_cases_json}"
    )


def assertion_prompt(framework: str, generated_tests: str, test_cases_json: str) -> str:
    return (
        "Improve these tests by adding robust assertions and exception checks. Return code only.\n"
        f"Framework: {framework}\n"
        f"Generated tests:\n{generated_tests}\n\n"
        f"Test cases:\n{test_cases_json}"
    )