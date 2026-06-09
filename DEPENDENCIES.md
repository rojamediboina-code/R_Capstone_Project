# Dependency Map

## 1. Logical Component Dependencies
1. Schemas -> used by all layers.
2. LLM Service -> used by all agents.
3. Agents -> used by orchestrator.
4. Orchestrator -> used by API routes.
5. API -> used by frontend services.
6. Frontend services -> used by UI components/pages.

## 2. Backend Runtime Dependencies
- Python 3.12
- FastAPI
- Uvicorn
- Pydantic v2
- LangGraph
- httpx
- python-json-logger
- pytest
- pytest-asyncio

## 3. Frontend Runtime Dependencies
- Next.js 15
- React 19
- TypeScript
- TailwindCSS
- shadcn/ui (Radix primitives)
- @tanstack/react-query

## 4. External Services
- OpenAI API (latest GPT model configured via env).

## 5. Environment Variables
- OPENAI_API_KEY
- OPENAI_MODEL
- APP_ENV
- LOG_LEVEL
- REQUEST_TIMEOUT_SECONDS
- MAX_CODE_CHARS
- NEXT_PUBLIC_API_BASE_URL

## 6. Build and Deployment Dependencies
- Docker
- Docker Compose

## 7. Dependency Status Legend
- Done: implemented and wired.
- Partial: scaffolded, integration pending.
- Pending: not yet implemented.