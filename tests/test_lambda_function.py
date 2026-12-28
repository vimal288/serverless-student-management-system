import json
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

# Make the Lambda source importable when pytest runs from the repository root.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lambda"))
import lambda_function


@pytest.fixture
def table_mock(monkeypatch):
    table = MagicMock()
    monkeypatch.setattr(lambda_function, "table", table)
    return table


def make_event(method, path, body=None):
    return {
        "requestContext": {"http": {"method": method}},
        "rawPath": path,
        "body": json.dumps(body) if body is not None else None,
        "isBase64Encoded": False,
    }


def decode(response):
    return json.loads(response["body"])


def test_register_student_returns_created_response(table_mock):
    result = lambda_function.lambda_handler(
        make_event("POST", "/students", {
            "name": "Demo Student",
            "email": "demo@example.com",
            "course": "AWS and DevOps",
        }),
        None,
    )

    payload = decode(result)
    assert result["statusCode"] == 201
    assert payload["student"]["name"] == "Demo Student"
    assert payload["student"]["student_id"]
    table_mock.put_item.assert_called_once()


def test_register_student_requires_fields(table_mock):
    result = lambda_function.lambda_handler(
        make_event("POST", "/students", {"name": "Demo Student"}),
        None,
    )

    assert result["statusCode"] == 400
    assert "required" in decode(result)["error"]
    table_mock.put_item.assert_not_called()


def test_list_students_returns_items(table_mock):
    table_mock.scan.return_value = {
        "Items": [{"student_id": "demo-id", "name": "Demo Student"}]
    }

    result = lambda_function.lambda_handler(
        make_event("GET", "/students"),
        None,
    )

    assert result["statusCode"] == 200
    assert decode(result)["count"] == 1
    assert decode(result)["students"][0]["student_id"] == "demo-id"


def test_add_marks_rejects_score_above_maximum(table_mock):
    result = lambda_function.lambda_handler(
        make_event("POST", "/marks", {
            "student_id": "demo-id",
            "subject": "Cloud Computing",
            "score": 110,
            "max_score": 100,
        }),
        None,
    )

    assert result["statusCode"] == 400
    assert "Invalid" in decode(result)["error"]
    table_mock.update_item.assert_not_called()


def test_unknown_route_returns_404(table_mock):
    result = lambda_function.lambda_handler(
        make_event("GET", "/not-a-route"),
        None,
    )

    assert result["statusCode"] == 404
    assert decode(result)["error"] == "API endpoint not found"
