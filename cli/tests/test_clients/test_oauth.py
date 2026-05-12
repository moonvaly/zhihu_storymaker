"""Test OAuthClient with mocked HTTP responses."""

import pytest
from pytest_httpx import HTTPXMock

from zhihu_cli.clients.oauth import OAuthClient
from zhihu_cli.clients.base import ZhihuAPIError


def test_get_access_token_success(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="POST",
        url="https://openapi.zhihu.com/access_token",
        json={
            "access_token": "tok_abc123",
            "token_type": "Bearer",
            "expires_in": 3600,
        },
    )

    with OAuthClient() as client:
        result = client.get_access_token(
            app_id="app123",
            app_key="key123",
            code="auth_code",
            redirect_uri="https://example.com/callback",
        )

    assert result.access_token == "tok_abc123"
    assert result.token_type == "Bearer"
    assert result.expires_in == 3600


def test_get_user_info_success(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="GET",
        url="https://openapi.zhihu.com/user",
        json={
            "uid": 12345,
            "fullname": "Test User",
            "gender": "male",
            "headline": "Developer",
            "description": "A description",
            "avatar_path": "https://avatar.jpg",
            "email": "user@test.com",
            "phone_no": "13800000000",
        },
    )

    with OAuthClient() as client:
        result = client.get_user_info("test_token")

    assert result.uid == 12345
    assert result.fullname == "Test User"
    assert result.email == "user@test.com"


def test_get_user_info_auth_error(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="GET",
        url="https://openapi.zhihu.com/user",
        json={"code": 401, "data": "Access token is not valid"},
    )

    with pytest.raises(ZhihuAPIError, match="Access token is not valid"):
        with OAuthClient() as client:
            client.get_user_info("bad_token")


def test_get_user_info_user_not_found(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="GET",
        url="https://openapi.zhihu.com/user",
        json={"code": 404, "data": "User don't exist"},
    )

    with pytest.raises(ZhihuAPIError, match="User don't exist"):
        with OAuthClient() as client:
            client.get_user_info("valid_token_for_missing_user")


def test_get_followers_success(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="GET",
        url="https://openapi.zhihu.com/user/followers?page=0&per_page=10",
        json=[
            {
                "uid": 1,
                "hash_id": "hash1",
                "fullname": "Follower One",
                "gender": "female",
                "headline": "Follower",
                "description": "",
                "avatar_path": "https://avatar1.jpg",
                "url": "https://zhihu.com/people/hash1",
                "email": "",
                "phone_no": "",
            },
            {
                "uid": 2,
                "hash_id": "hash2",
                "fullname": "Follower Two",
                "gender": "Unknown",
                "headline": "",
                "description": "",
                "avatar_path": "",
                "url": "",
                "email": "",
                "phone_no": "",
            },
        ],
    )

    with OAuthClient() as client:
        result = client.get_followers("test_token")

    assert len(result) == 2
    assert result[0].uid == 1
    assert result[0].fullname == "Follower One"
    assert result[1].gender == "Unknown"


def test_get_followers_custom_pagination(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="GET",
        url="https://openapi.zhihu.com/user/followers?page=2&per_page=5",
        json=[],
    )

    with OAuthClient() as client:
        result = client.get_followers("test_token", page=2, per_page=5)

    assert result == []


def test_get_followers_auth_error(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="GET",
        url="https://openapi.zhihu.com/user/followers?page=0&per_page=10",
        json={"code": 401, "data": "Access token is not valid"},
    )

    with pytest.raises(ZhihuAPIError):
        with OAuthClient() as client:
            client.get_followers("bad_token")
