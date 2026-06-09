# Unit Test Creator Agent

## Overview

AI-powered multi-agent system that analyzes source code and generates executable unit tests automatically.

## Features

* Code Analysis
* Test Case Generation
* Test Writing
* Assertion Generation
* PyTest Support
* Jest Support

## Architecture

Orchestrator
→ Analysis Agent
→ Test Case Agent
→ Test Writer Agent
→ Assertion Agent

## Run

Backend

```bash
uvicorn app.main:app --reload
```

Frontend

```bash
npm install
npm run dev
```

## Current Status

Phase 0: Planning & Documentation
