"""Test Community CLI commands via CliRunner."""

import pytest
from typer.testing import CliRunner
from pytest_httpx import HTTPXMock

from zhihu_cli.main import app

runner = CliRunner()


def test_community_help():
    result = runner.invoke(app, ["community", "--help"])
    assert result.exit_code == 0
    assert "ring-detail" in result.stdout
    assert "story-list" in result.stdout
    assert "story-detail" in result.stdout
    assert "publish" in result.stdout


def test_ring_detail_json_output(httpx_mock: HTTPXMock, monkeypatch):
    monkeypatch.setenv("app_key", "test_key")
    monkeypatch.setenv("app_secret", "test_secret")
    monkeypatch.setenv("zhihu_bear_token", "test_token")

    httpx_mock.add_response(
        url="https://openapi.zhihu.com/openapi/ring/detail?ring_id=123&page_size=20&page_num=1",
        json={
            "status": 0,
            "msg": "success",
            "data": {
                "ring_info": {
                    "ring_id": "123",
                    "ring_name": "Test Ring",
                    "ring_desc": "Desc",
                    "ring_avatar": "",
                    "membership_num": 10,
                    "discussion_num": 5,
                },
                "contents": [],
            },
        },
    )

    result = runner.invoke(app, ["community", "ring-detail", "--ring-id", "123"])
    assert result.exit_code == 0
    assert "Test Ring" in result.stdout


def test_story_list_json_output(httpx_mock: HTTPXMock, monkeypatch):
    monkeypatch.setenv("app_key", "test_key")
    monkeypatch.setenv("app_secret", "test_secret")
    monkeypatch.setenv("zhihu_bear_token", "test_token")

    httpx_mock.add_response(
        url="https://openapi.zhihu.com/openapi/hackathon_story/list",
        json={"status": 0, "msg": "success", "data": []},
    )

    result = runner.invoke(app, ["community", "story-list"])
    assert result.exit_code == 0
    assert "success" in result.stdout


def test_story_detail_json_output(httpx_mock: HTTPXMock, monkeypatch):
    monkeypatch.setenv("app_key", "test_key")
    monkeypatch.setenv("app_secret", "test_secret")
    monkeypatch.setenv("zhihu_bear_token", "test_token")

    httpx_mock.add_response(
        url="https://openapi.zhihu.com/openapi/hackathon_story/detail?work_id=1001",
        json={
            "status": 0,
            "msg": "success",
            "data": {
                "work_id": "1001",
                "chapter_name": "Ch1",
                "author_avatar": "",
                "author_name": "Author",
                "labels": [],
                "introduction": "",
                "content": "Story content",
            },
        },
    )

    result = runner.invoke(app, ["community", "story-detail", "--work-id", "1001"])
    assert result.exit_code == 0
    assert "Story content" in result.stdout


def test_publish_json_output(httpx_mock: HTTPXMock, monkeypatch):
    monkeypatch.setenv("app_key", "test_key")
    monkeypatch.setenv("app_secret", "test_secret")
    monkeypatch.setenv("zhihu_bear_token", "test_token")

    httpx_mock.add_response(
        url="https://openapi.zhihu.com/openapi/publish/pin",
        method="POST",
        json={"status": 0, "msg": "success", "data": {"content_token": "tok_xyz"}},
    )

    result = runner.invoke(
        app,
        ["community", "publish", "--ring-id", "123", "--content", "Hello world"],
    )
    assert result.exit_code == 0
    assert "tok_xyz" in result.stdout
