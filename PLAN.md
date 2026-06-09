# Implementation Plan (2 Weeks)

## Phase 1: Specifications, Architecture, Data Models
- Finalize requirement and spec docs.
- Define architecture and agent contracts.
- Define Pydantic data models.
Gate: all mandatory docs approved.

## Phase 2: Schemas and API Contracts
- Implement request/response schemas.
- Implement structured error model.
- Freeze REST contracts.
Gate: endpoint contracts validated.

## Phase 3: Code Analysis Agent
- Parse source using heuristics + LLM extraction.
- Return strict `CodeAnalysis` schema.
Gate: schema-valid output for Python/JS samples.

## Phase 4: Test Case Generator Agent
- Generate happy/edge/boundary/negative/error test cases.
- Enforce output schema validation.
Gate: at least 1 case per category where applicable.

## Phase 5: Test Writer Agent
- Generate executable PyTest/Jest files.
- Apply naming and layout conventions.
Gate: generated output structurally valid for framework.

## Phase 6: Assertion Agent
- Enrich tests with strong assertions and exception checks.
Gate: all generated tests include assertions.

## Phase 7: Orchestrator
- Sequence all agents.
- Add request ID, timing, and failure handling.
Gate: end-to-end pipeline returns unified result.

## Phase 8: FastAPI Backend
- Routes, middleware, CORS, health endpoint.
- Error handlers with consistent schema.
Gate: API endpoints functional with sample payloads.

## Phase 9: Next.js Frontend
- Code input UI, framework selector, generate action.
- Display analysis/cases/tests, download support.
Gate: user workflow complete.

## Phase 10: Integration Testing
- Backend unit tests and route tests.
- Frontend UI smoke tests.
Gate: test suite green for MVP-critical scenarios.

## Phase 11: Documentation Finalization
- Update README and deployment docs.
- Document known limitations and extension points.
Gate: demo-ready and reproducible setup.

## Sequencing Rule
No phase starts until prior gate is satisfied.