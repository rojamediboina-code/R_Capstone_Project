from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Literal, NotRequired, TypedDict

from agents.assertion_agent import AssertionAgent
from agents.code_analysis_agent import CodeAnalysisAgent
from agents.test_case_generator_agent import TestCaseGeneratorAgent
from agents.test_validation_agent import TestValidationAgent
from agents.test_writer_agent import TestWriterAgent
from langgraph.graph import END, START, StateGraph
from schemas.models import CodeAnalysis, Framework, TestCase, TestCaseType


@dataclass
class PipelineResult:
    analysis: CodeAnalysis
    test_cases: list[TestCase]
    generated_tests: str
    duration_ms: float
    graph_path: str


class PipelineState(TypedDict):
    code: str
    framework: Framework
    analysis: NotRequired[CodeAnalysis]
    test_cases: NotRequired[list[TestCase]]
    target_name: NotRequired[str]
    graph_path: NotRequired[str]
    raw_tests: NotRequired[str]
    generated_tests: NotRequired[str]


class OrchestratorAgent:
    def __init__(
        self,
        analysis_agent: CodeAnalysisAgent,
        test_case_agent: TestCaseGeneratorAgent,
        test_validation_agent: TestValidationAgent,
        test_writer_agent: TestWriterAgent,
        assertion_agent: AssertionAgent,
    ) -> None:
        self._analysis_agent = analysis_agent
        self._test_case_agent = test_case_agent
        self._test_validation_agent = test_validation_agent
        self._test_writer_agent = test_writer_agent
        self._assertion_agent = assertion_agent
        self._graph = self._build_graph()

    def _build_graph(self):
        graph = StateGraph(PipelineState)
        graph.add_node("analyze", self._analyze_node)
        graph.add_node("generate_cases", self._generate_cases_node)
        graph.add_node("augment_error_cases", self._augment_error_cases_node)
        graph.add_node("validate_cases", self._validate_cases_node)
        graph.add_node("write_tests", self._write_tests_node)
        graph.add_node("add_assertions", self._add_assertions_node)

        graph.add_edge(START, "analyze")
        graph.add_edge("analyze", "generate_cases")
        graph.add_conditional_edges(
            "generate_cases",
            self._route_after_generate_cases,
            {
                "augment_error_cases": "augment_error_cases",
                "validate_cases": "validate_cases",
            },
        )
        graph.add_edge("augment_error_cases", "validate_cases")
        graph.add_edge("validate_cases", "write_tests")
        graph.add_edge("write_tests", "add_assertions")
        graph.add_edge("add_assertions", END)

        return graph.compile()

    async def _analyze_node(self, state: PipelineState) -> PipelineState:
        analysis = await self._analysis_agent.run(state["code"])
        target_name = self._pick_target_name(analysis)
        return {"analysis": analysis, "target_name": target_name}

    def _pick_target_name(self, analysis: CodeAnalysis) -> str:
        if not analysis.functions:
            return "target_function"

        preferred = [name for name in analysis.functions if not name.startswith("_")]
        if preferred:
            return preferred[0]

        return analysis.functions[0]

    async def _generate_cases_node(self, state: PipelineState) -> PipelineState:
        generation = await self._test_case_agent.run(state["analysis"])
        graph_path = "error_augmented" if self._analysis_needs_error_path(state["analysis"]) else "standard"
        return {"test_cases": generation.testCases, "graph_path": graph_path}

    def _route_after_generate_cases(self, state: PipelineState) -> Literal["augment_error_cases", "validate_cases"]:
        if self._analysis_needs_error_path(state["analysis"]):
            return "augment_error_cases"
        return "validate_cases"

    async def _augment_error_cases_node(self, state: PipelineState) -> PipelineState:
        test_cases = list(state["test_cases"])
        if any(case.type == TestCaseType.ERROR for case in test_cases):
            return {"test_cases": test_cases}

        analysis = state["analysis"]
        exception_name = "Exception"
        if analysis.guardConditions:
            first_guard = next((guard for guard in analysis.guardConditions if guard.raises), analysis.guardConditions[0])
            if first_guard.exception:
                exception_name = first_guard.exception
        elif analysis.exceptions:
            exception_name = analysis.exceptions[0]

        error_case = TestCase(
            name=f"{state['target_name']}_error_path",
            type=TestCaseType.ERROR,
            input={param: None for param in analysis.parameters},
            expected={"kind": "exception", "exception": exception_name},
        )
        test_cases.append(error_case)
        return {"test_cases": test_cases}

    def _analysis_needs_error_path(self, analysis: CodeAnalysis) -> bool:
        return any(guard.raises for guard in analysis.guardConditions) or bool(analysis.exceptions)

    async def _validate_cases_node(self, state: PipelineState) -> PipelineState:
        validated = await self._test_validation_agent.run(state["analysis"], state["test_cases"])
        return {"test_cases": validated}

    async def _write_tests_node(self, state: PipelineState) -> PipelineState:
        raw_tests = await self._test_writer_agent.run(
            state["framework"],
            state["target_name"],
            state["code"],
            state["analysis"],
            state["test_cases"],
        )
        return {"raw_tests": raw_tests}

    async def _add_assertions_node(self, state: PipelineState) -> PipelineState:
        final_tests = await self._assertion_agent.run(
            state["framework"],
            state["raw_tests"],
            state["test_cases"],
        )
        return {"generated_tests": final_tests}

    async def analyze(self, code: str) -> CodeAnalysis:
        return await self._analysis_agent.run(code)

    async def generate_tests(self, code: str, framework: Framework) -> PipelineResult:
        start = time.perf_counter()

        final_state = await self._graph.ainvoke({"code": code, "framework": framework})
        analysis = final_state["analysis"]
        validated_test_cases = final_state["test_cases"]
        final_tests = final_state["generated_tests"]
        graph_path = final_state.get("graph_path", "standard")

        duration_ms = round((time.perf_counter() - start) * 1000, 2)

        return PipelineResult(
            analysis=analysis,
            test_cases=validated_test_cases,
            generated_tests=final_tests,
            duration_ms=duration_ms,
            graph_path=graph_path,
        )