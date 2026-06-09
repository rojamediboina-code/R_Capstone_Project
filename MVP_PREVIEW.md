# MVP Preview (2 Weeks)

## Demo Narrative
1. User opens web app.
2. User pastes a function/class in Python or JavaScript.
3. User selects framework (`pytest` or `jest`).
4. User clicks `Generate Tests`.
5. System performs analysis -> case generation -> test writing -> assertions.
6. UI displays:
   - analysis summary
   - generated test cases
   - final test file
7. User clicks `Download` to save generated test file.

## MVP Scope Summary
- Multi-agent orchestrated backend.
- FastAPI REST API with structured responses.
- Next.js UI for generation workflow.
- Error-safe flow with request tracking.

## Expected Demo Duration
5-7 minutes including Python and JavaScript examples.

## MVP Risks
- LLM output variability.
- Latency spikes.
- Complex source input quality.

## MVP Mitigations
- Strict Pydantic schemas and retries.
- Timeout handling and user feedback.
- Input limits and guardrails.