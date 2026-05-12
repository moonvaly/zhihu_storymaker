"""Test Data API Bearer + Timestamp header generation."""

from zhihu_cli.auth.data import get_data_headers


def test_get_data_headers_contains_authorization():
    result = get_data_headers("my_bearer_token")
    assert result["Authorization"] == "Bearer my_bearer_token"


def test_get_data_headers_contains_timestamp():
    result = get_data_headers("token")
    assert "X-Request-Timestamp" in result
    assert result["X-Request-Timestamp"].isdigit()


def test_get_data_headers_contains_content_type():
    result = get_data_headers("token")
    assert result["Content-Type"] == "application/json"


def test_get_data_headers_uses_custom_timestamp():
    result = get_data_headers("token", timestamp=1700000000)
    assert result["X-Request-Timestamp"] == "1700000000"


def test_get_data_headers_returns_three_headers():
    result = get_data_headers("token")
    assert len(result) == 3
