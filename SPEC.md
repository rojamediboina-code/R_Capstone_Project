# Technical Specification

## 1. Architecture Style
Layered clean architecture with multi-agent orchestration.

### Layers
1. API Layer: FastAPI routes and request/response contracts.
2. Orchestration Layer: workflow coordination and timing.
3. Agent Layer: analysis, case generation, writer, assertions.
4. Service Layer: LLM provider client + prompt service.
5. Schema Layer: Pydantic models.

## 2. Agent Contracts

### 2.1 Code Analysis Agent Output
```json
{
  "functions": [],
  "classes": [],
  "parameters": [],
  "returnType": "",
  "exceptions": [],
  "dependencies": []
}
```

### 2.2 Test Case Generator Output
```json
{
  "testCases": [
    {
      "name": "",
      "type": "happy|edge|boundary|negative|error",
      "input": {},
      "expected": {}
    }
  ]
}
```

### 2.3 Test Writer Output
- String: generated executable unit test file content.

### 2.4 Assertion Agent Output
- String: final executable test file with assertions.

## 3. API Endpoints

### POST /api/analyze
Request:
```json
{
  "code": "..."
}
```
Response:
```json
{
  "success": true,
  "requestId": "uuid",
  "analysis": {}
}
```

### POST /api/generate-tests
Request:
```json
{
  "code": "...",
  "framework": "pytest"
}
```
Response:
```json
{
  "success": true,
  "requestId": "uuid",
  "analysis": {},
  "testCases": [],
  "generatedTests": "...",
  "durationMs": 1234
}
```

## 4. Error Response Contract
```json
{
  "success": false,
  "requestId": "uuid",
  "error": {
    "code": "INVALID_CODE|UNSUPPORTED_LANGUAGE|LLM_FAILURE|TIMEOUT|VALIDATION_ERROR|EMPTY_INPUT",
    "message": "Human-readable message"
  }
}
```

## 5. Security Controls
1. Input length cap.
2. Prompt sanitization.
3. No source code execution.
4. Framework allow-list.
5. Timeout enforcement per request.

## 6. Observability
1. Structured logs in JSON style.
2. Correlation/request ID.
3. Step-level agent timings.
4. Overall duration metrics.
5. Failure reason taxonomy.

## 7. Performance Targets
- P50 end-to-end <= 15s.
- P95 end-to-end <= 30s.
- Input cap prevents resource abuse.

## 8. Quality Gates
- Static typing enabled.
- Unit tests for core orchestrator and routes.
- Contract validation for all agent outputs.