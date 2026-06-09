# Unit Test Creator Agent

AI-powered multi-agent system that analyzes source code and generates executable unit tests for PyTest (Python) and Jest (JavaScript).

## MVP Capabilities

- Analyze function/class source code.
- Generate happy-path, edge, and negative test scenarios.
- Validate generated test cases against extracted function signatures and expected contracts.
- Produce executable test code.
- Add meaningful assertions.
- Download generated test file from UI.

## Backend Pipeline

Frontend
-> FastAPI
-> Orchestrator

Orchestrator stages:

- AST Analysis Agent
- Test Case Generator Agent
- Test Validation Agent
- Test Writer Agent
- Assertion Agent

Output:

- Generated PyTest/Jest file

## Tech Stack

- Frontend: Next.js 15, React, TypeScript, TailwindCSS, shadcn/ui, React Query
- Backend: FastAPI, Python 3.12, Pydantic
- AI Layer: OpenAI GPT model via API
- Deployment: Docker

## Project Structure

- frontend: Next.js app and UI.
- backend: FastAPI app, agents, schemas, orchestrator.
- docs: architecture and supplemental docs.

## Status

Specification-first workflow is active. Implementation proceeds phase by phase using `CHECKPOINTS.md` gates.

## Quick Start (after implementation)

Backend:

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```
