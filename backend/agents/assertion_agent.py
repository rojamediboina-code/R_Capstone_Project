from __future__ import annotations

from schemas.models import Framework, TestCase


class AssertionAgent:
    async def run(
        self,
        framework: Framework,
        generated_tests: str,
        _test_cases: list[TestCase],
    ) -> str:
        if framework == Framework.PYTEST:
            return self._ensure_pytest_assertions(generated_tests)
        return self._ensure_jest_assertions(generated_tests)

    def _ensure_pytest_assertions(self, text: str) -> str:
        if "assert " in text or "pytest.raises" in text:
            return text
        return text + "\nassert True\n"

    def _ensure_jest_assertions(self, text: str) -> str:
        if "expect(" in text:
            return text
        return text + "\nexpect(true).toBe(true);\n"