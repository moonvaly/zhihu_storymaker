"""Test DataClient with mocked HTTP responses."""

import pytest
from pytest_httpx import HTTPXMock

from zhihu_cli.clients.data import DataClient
from zhihu_cli.models.data import ChatMessageRequest
from zhihu_cli.clients.base import ZhihuAPIError


CLIENT_KWARGS = {"bearer_token": "test_token"}


def test_hot_list_success(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="GET",
        url="https://developer.zhihu.com/api/v1/content/hot_list?Limit=5",
        json={
            "Code": 0,
            "Message": "success",
            "Data": {
                "Total": 2,
                "Items": [
                    {"Title": "Hot Q1", "Url": "https://zhihu.com/q1", "ThumbnailUrl": "", "Summary": "Summary 1"},
                    {"Title": "Hot Q2", "Url": "https://zhihu.com/q2", "ThumbnailUrl": "https://img.jpg", "Summary": ""},
                ],
            },
        },
    )

    with DataClient(**CLIENT_KWARGS) as client:
        result = client.hot_list(limit=5)

    assert result.Code == 0
    assert result.Data.Total == 2
    assert len(result.Data.Items) == 2
    assert result.Data.Items[0].Title == "Hot Q1"
    assert result.Data.Items[1].ThumbnailUrl == "https://img.jpg"


def test_hot_list_default_limit(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="GET",
        url="https://developer.zhihu.com/api/v1/content/hot_list?Limit=30",
        json={"Code": 0, "Message": "success", "Data": {"Total": 0, "Items": []}},
    )

    with DataClient(**CLIENT_KWARGS) as client:
        result = client.hot_list()

    assert result.Code == 0
    assert result.Data.Total == 0


def test_hot_list_auth_failure(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        url="https://developer.zhihu.com/api/v1/content/hot_list?Limit=30",
        json={"Code": 20001, "Message": "auth failed", "Data": None},
    )

    with pytest.raises(ZhihuAPIError, match="auth failed"):
        with DataClient(**CLIENT_KWARGS) as client:
            client.hot_list()


def test_global_search_success(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="GET",
        url="https://developer.zhihu.com/api/v1/content/global_search?Query=test&Count=5",
        json={
            "Code": 0,
            "Message": "success",
            "Data": {
                "HasMore": False,
                "Items": [
                    {
                        "Title": "Search Result",
                        "ContentType": "Answer",
                        "ContentID": "abc123",
                        "ContentText": "This is a <em>test</em> result",
                        "Url": "https://zhihu.com/answer/abc123",
                        "CommentCount": 10,
                        "VoteUpCount": 20,
                        "AuthorName": "Author",
                        "AuthorAvatar": "https://avatar.jpg",
                        "AuthorBadge": "",
                        "AuthorBadgeText": "",
                        "EditTime": 1700000000,
                        "AuthorityLevel": "2",
                    }
                ],
            },
        },
    )

    with DataClient(**CLIENT_KWARGS) as client:
        result = client.global_search("test", count=5)

    assert result.Code == 0
    assert len(result.Data.Items) == 1
    assert result.Data.Items[0].Title == "Search Result"
    assert result.Data.Items[0].VoteUpCount == 20


def test_zhihu_search_success(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="GET",
        url="https://developer.zhihu.com/api/v1/content/zhihu_search?Query=zhihu&Count=10",
        json={
            "Code": 0,
            "Message": "success",
            "Data": {
                "HasMore": False,
                "SearchHashId": "hash123",
                "Items": [],
            },
        },
    )

    with DataClient(**CLIENT_KWARGS) as client:
        result = client.zhihu_search("zhihu")

    assert result.Code == 0
    assert result.Data.SearchHashId == "hash123"
    assert result.Data.Items == []


def test_chat_non_streaming_success(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="POST",
        url="https://developer.zhihu.com/v1/chat/completions",
        json={
            "id": "chatcmpl-001",
            "object": "chat.completion",
            "created": 1700000000,
            "model": "zhida-fast-1p5",
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "Hello! How can I help?",
                    },
                    "finish_reason": "stop",
                }
            ],
        },
    )

    messages = [ChatMessageRequest(role="user", content="Hi")]
    with DataClient(**CLIENT_KWARGS) as client:
        result = client.chat(model="zhida-fast-1p5", messages=messages)

    assert result.id == "chatcmpl-001"
    assert result.model == "zhida-fast-1p5"
    assert len(result.choices) == 1
    assert result.choices[0].message.content == "Hello! How can I help?"


def test_chat_api_error(httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        method="POST",
        url="https://developer.zhihu.com/v1/chat/completions",
        status_code=400,
        json={
            "error": {
                "message": "Model not found",
                "type": "invalid_request_error",
                "code": "model_not_found",
            }
        },
    )

    messages = [ChatMessageRequest(role="user", content="Hi")]
    with pytest.raises(ZhihuAPIError, match="Model not found"):
        with DataClient(**CLIENT_KWARGS) as client:
            client.chat(model="invalid-model", messages=messages)


def test_chat_stream_success(httpx_mock: HTTPXMock):
    """Test streaming chat yields correct chunks."""
    httpx_mock.add_response(
        method="POST",
        url="https://developer.zhihu.com/v1/chat/completions",
        text='data: {"id":"cmpl-001","object":"chat.completion.chunk","created":1700000000,"model":"zhida-thinking-1p5","choices":[{"index":0,"delta":{"role":"assistant","reasoning_content":"Thinking..."},"finish_reason":null}]}\n'
             'data: {"id":"cmpl-001","object":"chat.completion.chunk","created":1700000000,"model":"zhida-thinking-1p5","choices":[{"index":0,"delta":{"content":"Answer"},"finish_reason":null}]}\n'
             'data: {"id":"cmpl-001","object":"chat.completion.chunk","created":1700000000,"model":"zhida-thinking-1p5","choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}\n'
             'data: [DONE]\n',
    )

    messages = [ChatMessageRequest(role="user", content="Question")]
    with DataClient(**CLIENT_KWARGS) as client:
        chunks = list(client.chat_stream(model="zhida-thinking-1p5", messages=messages))

    assert len(chunks) == 3
    assert chunks[0].choices[0].delta.reasoning_content == "Thinking..."
    assert chunks[1].choices[0].delta.content == "Answer"
    assert chunks[2].choices[0].finish_reason == "stop"


def test_chat_stream_skips_keepalive(httpx_mock: HTTPXMock):
    """Streaming skips heartbeat comments and malformed lines."""
    httpx_mock.add_response(
        method="POST",
        url="https://developer.zhihu.com/v1/chat/completions",
        text=': keep-alive\n'
             'data: [DONE]\n',
    )

    messages = [ChatMessageRequest(role="user", content="Hi")]
    with DataClient(**CLIENT_KWARGS) as client:
        chunks = list(client.chat_stream(model="zhida-fast-1p5", messages=messages))

    assert len(chunks) == 0


def test_chat_stream_propagates_error(httpx_mock: HTTPXMock):
    """Streaming raises ZhihuAPIError on error chunks."""
    httpx_mock.add_response(
        method="POST",
        url="https://developer.zhihu.com/v1/chat/completions",
        text='data: {"id":"cmpl-001","object":"chat.completion.chunk","created":1700000000,"model":"zhida-fast-1p5","choices":[{"index":0,"delta":{},"finish_reason":"error"}],"error":{"message":"Server error","code":"internal_error"}}\n',
    )

    messages = [ChatMessageRequest(role="user", content="Hi")]
    with pytest.raises(ZhihuAPIError, match="Server error"):
        with DataClient(**CLIENT_KWARGS) as client:
            list(client.chat_stream(model="zhida-fast-1p5", messages=messages))
