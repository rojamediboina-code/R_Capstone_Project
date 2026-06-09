# Agent Specifications

## Agent Architecture

### Orchestrator Agent

Input:

* Source code
* Framework selection

Output:

* Generated unit tests

Responsibilities:

* Coordinate workflow
* Manage failures

---

### Code Analysis Agent

Input:

* Source code

Output Schema

{
"functions": [],
"classes": [],
"parameters": [],
"returnType": "",
"exceptions": []
}

---

### Test Case Generator Agent

Input:

* Analysis output

Output Schema

{
"testCases": [
{
"name": "",
"type": "happy|edge|negative",
"input": {},
"expected": {}
}
]
}

---

### Test Writer Agent

Input:

* Test cases
* Framework

Output

Generated test file.

---

### Assertion Agent

Input:

* Test cases

Output

Assertions appended to tests.

---

## API Contracts

POST /analyze

Request:
{
"code": "..."
}

Response:
{
"analysis": {}
}

POST /generate-tests

Request:
{
"code": "...",
"framework": "pytest"
}

Response:
{
"tests": "..."
}

---

## Data Model

GenerationRequest

* id
* code
* framework
* timestamp

GenerationResult

* id
* analysis
* testCases
* generatedTests
* status
