from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from main import app


def test_analyze_endpoint_success() -> None:
    client = TestClient(app)

    response = client.post(
        "/api/analyze",
        json={"code": "def add(a, b):\n    return a + b\n"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert "requestId" in payload
    assert "analysis" in payload


def test_generate_tests_endpoint_success() -> None:
    client = TestClient(app)

    response = client.post(
        "/api/generate-tests",
        json={
            "code": "def add(a, b):\n    return a + b\n",
            "framework": "pytest",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert payload["generatedTests"]
    assert payload["graphPath"] in {"standard", "error_augmented"}

    output_dir = Path(__file__).resolve().parents[2] / "tests" / "TestCases_OutputResults"
    output_file = output_dir / f"generated_tests_{payload['requestId']}.py"
    assert output_file.exists()
    assert output_file.read_text(encoding="utf-8") == payload["generatedTests"]
    output_file.unlink()


def test_generate_tests_empty_input() -> None:
    client = TestClient(app)

    response = client.post(
        "/api/generate-tests",
        json={"code": "", "framework": "pytest"},
    )

    assert response.status_code in {400, 422}
    payload = response.json()
    assert payload["success"] is False
    assert "error" in payload