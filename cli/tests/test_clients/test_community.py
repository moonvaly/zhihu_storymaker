"""Test CommunityClient with mocked HTTP responses."""

import pytest
from pytest_httpx import HTTPXMock

from zhihu_cli.clients.community import CommunityClient
from zhihu_cli.clients.base import ZhihuAPIError


CLIENT_KWARGS = {"app_key": "test_key", "app_secret": "test_secret"}


def test_ring_detail_success(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="GET",
        url="https://openapi.zhihu.com/openapi/ring/detail?ring_id=123&page_size=20&page_num=1",
        json={
            "status": 0,
            "msg": "success",
            "data": {
                "ring_info": {
                    "ring_id": "123",
                    "ring_name": "Test Ring",
                    "ring_desc": "A test ring",
                    "ring_avatar": "https://example.com/avatar.jpg",
                    "membership_num": 100,
                    "discussion_num": 50,
                },
                "contents": [
                    {
                        "pin_id": 1,
                        "title": "Test Pin",
                        "content": "Hello world",
                        "author_name": "Tester",
                        "images": [],
                        "publish_time": 1700000000,
                        "like_num": 10,
                        "comment_num": 5,
                        "fav_num": 2,
                        "share_num": 1,
                        "comments": [
                            {
                                "comment_id": 100,
                                "content": "Nice!",
                                "author_name": "Commenter",
                                "author_token": "tok",
                                "like_count": 3,
                                "reply_count": 0,
                                "publish_time": 1700000100,
                            }
                        ],
                    }
                ],
            },
        },
    )

    with CommunityClient(**CLIENT_KWARGS) as client:
        result = client.ring_detail("123")

    assert result.status == 0
    assert result.msg == "success"
    assert result.data.ring_info.ring_name == "Test Ring"
    assert result.data.ring_info.membership_num == 100
    assert len(result.data.contents) == 1
    assert result.data.contents[0].pin_id == 1
    assert len(result.data.contents[0].comments) == 1


def test_ring_detail_auth_failure(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="GET",
        url="https://openapi.zhihu.com/openapi/ring/detail?ring_id=bad&page_size=20&page_num=1",
        json={"status": 1, "msg": "auth failed", "data": None},
    )

    with pytest.raises(ZhihuAPIError, match="auth failed"):
        with CommunityClient(**CLIENT_KWARGS) as client:
            client.ring_detail("bad")


def test_story_list_success(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="GET",
        url="https://openapi.zhihu.com/openapi/hackathon_story/list",
        json={
            "status": 0,
            "msg": "success",
            "data": [
                {
                    "work_id": "1001",
                    "title": "Story One",
                    "artwork": "https://example.com/art1.jpg",
                    "tab_artwork": "https://example.com/tab1.jpg",
                    "description": "First story",
                    "labels": ["scifi"],
                },
                {
                    "work_id": "1002",
                    "title": "Story Two",
                    "artwork": "",
                    "tab_artwork": "",
                    "description": "",
                    "labels": [],
                },
            ],
        },
    )

    with CommunityClient(**CLIENT_KWARGS) as client:
        result = client.story_list()

    assert result.status == 0
    assert len(result.data) == 2
    assert result.data[0].work_id == "1001"
    assert result.data[0].labels == ["scifi"]
    assert result.data[1].artwork == ""


def test_story_detail_success(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="GET",
        url="https://openapi.zhihu.com/openapi/hackathon_story/detail?work_id=1001",
        json={
            "status": 0,
            "msg": "success",
            "data": {
                "work_id": "1001",
                "chapter_name": "Chapter 1",
                "author_avatar": "https://example.com/avatar.jpg",
                "author_name": "Author Name",
                "labels": ["scifi"],
                "introduction": "A great story",
                "content": "Once upon a time...",
            },
        },
    )

    with CommunityClient(**CLIENT_KWARGS) as client:
        result = client.story_detail(1001)

    assert result.status == 0
    assert result.data.work_id == "1001"
    assert result.data.chapter_name == "Chapter 1"
    assert result.data.content == "Once upon a time..."


def test_story_detail_not_found(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="GET",
        url="https://openapi.zhihu.com/openapi/hackathon_story/detail?work_id=999",
        json={"status": 1, "msg": "story not found", "data": None},
    )

    with pytest.raises(ZhihuAPIError, match="story not found"):
        with CommunityClient(**CLIENT_KWARGS) as client:
            client.story_detail(999)


def test_publish_pin_success(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="POST",
        url="https://openapi.zhihu.com/openapi/publish/pin",
        json={
            "status": 0,
            "msg": "success",
            "data": {"content_token": "tok_12345"},
        },
    )

    with CommunityClient(**CLIENT_KWARGS) as client:
        result = client.publish_pin(ring_id="123", content="Hello world", title="Greeting")

    assert result.status == 0
    assert result.data.content_token == "tok_12345"


def test_publish_pin_minimal_params(httpx_mock: HTTPXMock):
    """Verify publish works with only required params (no title, no images)."""
    httpx_mock.add_response(
        method="POST",
        url="https://openapi.zhihu.com/openapi/publish/pin",
        json={"status": 0, "msg": "success", "data": {"content_token": "tok_min"}},
    )

    with CommunityClient(**CLIENT_KWARGS) as client:
        result = client.publish_pin(ring_id="456", content="Minimal post")

    assert result.data.content_token == "tok_min"


def test_community_client_context_manager():
    """Verify client works as context manager."""
    with CommunityClient(**CLIENT_KWARGS) as client:
        assert client._app_key == "test_key"
        assert client._app_secret == "test_secret"
