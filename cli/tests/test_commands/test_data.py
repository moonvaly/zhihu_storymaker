"""Test Data CLI commands via CliRunner."""

from typer.testing import CliRunner
from pytest_httpx import HTTPXMock

from zhihu_cli.main import app

runner = CliRunner()


def test_data_help():
    result = runner.invoke(app, ["data", "--help"])
    assert result.exit_code == 0
    assert "hot-list" in result.stdout
    assert "global-search" in result.stdout
    assert "zhihu-search" in result.stdout
    assert "chat" in result.stdout


def test_hot_list_json_output(httpx_mock: HTTPXMock, monkeypatch):
    monkeypatch.setenv("zhihu_bear_token", "test_token")
    monkeypatch.setenv("app_key", "dummy")
    monkeypatch.setenv("app_secret", "dummy")

    httpx_mock.add_response(
        url="https://developer.zhihu.com/api/v1/content/hot_list?Limit=30",
        json={"Code": 0, "Message": "success", "Data": {"Total": 0, "Items": []}},
    )

    result = runner.invoke(app, ["data", "hot-list"])
    assert result.exit_code == 0
    assert "success" in result.stdout


def test_global_search_json_output(httpx_mock: HTTPXMock, monkeypatch):
    monkeypatch.setenv("zhihu_bear_token", "test_token")
    monkeypatch.setenv("app_key", "dummy")
    monkeypatch.setenv("app_secret", "dummy")

    httpx_mock.add_response(
        url="https://developer.zhihu.com/api/v1/content/global_search?Query=test&Count=10",
        json={
            "Code": 0,
            "Message": "success",
            "Data": {"HasMore": False, "Items": []},
        },
    )

    result = runner.invoke(app, ["data", "global-search", "--query", "test"])
    assert result.exit_code == 0


def test_chat_non_streaming(httpx_mock: HTTPXMock, monkeypatch):
    monkeypatch.setenv("zhihu_bear_token", "test_token")
    monkeypatch.setenv("app_key", "dummy")
    monkeypatch.setenv("app_secret", "dummy")

    httpx_mock.add_response(
        url="https://developer.zhihu.com/v1/chat/completions",
        method="POST",
        json={
            "id": "chatcmpl-001",
            "object": "chat.completion",
            "created": 1700000000,
            "model": "zhida-fast-1p5",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": "Hello!"},
                    "finish_reason": "stop",
                }
            ],
        },
    )

    result = runner.invoke(
        app,
        ["data", "chat", "--model", "zhida-fast-1p5", "--message", "Hi"],
    )
    assert result.exit_code == 0
    assert "Hello!" in result.stdout
