# Copilot Agent Prompt Sequences

## Analysis Prompt

Analyze the provided source code.

Extract:

* Functions
* Classes
* Parameters
* Return values
* Exceptions
* Edge cases

Return JSON only.

---

## Test Case Prompt

Generate:

* Happy path tests
* Edge cases
* Negative tests

Return structured JSON.

---

## Test Writer Prompt

Generate executable unit tests.

Framework:
{{framework}}

Use provided test cases.

---

## Assertion Prompt

Generate assertions for each test.

Return valid framework syntax only.
