"""Test OAuth CLI commands via CliRunner."""

from typer.testing import CliRunner
from pytest_httpx import HTTPXMock

from zhihu_cli.main import app

runner = CliRunner()


def test_oauth_help():
    result = runner.invoke(app, ["oauth", "--help"])
    assert result.exit_code == 0
    assert "get-token" in result.stdout
    assert "user-info" in result.stdout
    assert "followers" in result.stdout


def test_get_access_token_json_output(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="POST",
        url="https://openapi.zhihu.com/access_token",
        json={"access_token": "tok_test", "token_type": "Bearer", "expires_in": 3600},
    )

    result = runner.invoke(
        app,
        [
            "oauth",
            "get-token",
            "--app-id", "app123",
            "--app-key", "key123",
            "--code", "auth_code",
        ],
    )
    assert result.exit_code == 0
    assert "tok_test" in result.stdout


def test_user_info_json_output(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="GET",
        url="https://openapi.zhihu.com/user",
        json={
            "uid": 1,
            "fullname": "Test User",
            "gender": "male",
            "headline": "Dev",
            "description": "",
            "avatar_path": "",
            "email": "",
            "phone_no": "",
        },
    )

    result = runner.invoke(app, ["oauth", "user-info", "--access-token", "tok"])
    assert result.exit_code == 0
    assert "Test User" in result.stdout


def test_followers_json_output(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="GET",
        url="https://openapi.zhihu.com/user/followers?page=0&per_page=10",
        json=[],
    )

    result = runner.invoke(app, ["oauth", "followers", "--access-token", "tok"])
    assert result.exit_code == 0
    assert "[]" in result.stdout
