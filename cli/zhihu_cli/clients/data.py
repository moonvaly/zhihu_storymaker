"""Data API client — Bearer token + X-Request-Timestamp authentication.

Endpoints:
  - GET  /api/v1/content/hot_list       → hot_list()
  - GET  /api/v1/content/global_search  → global_search()
  - GET  /api/v1/content/zhihu_search   → zhihu_search()
  - POST /v1/chat/completions           → chat() / chat_stream()
"""

import json
from typing import Any, Generator

import httpx

from zhihu_cli.auth.data import get_data_headers
from zhihu_cli.clients.base import BaseClient, ZhihuAPIError
from zhihu_cli.models.common import DataResponse
from zhihu_cli.models.data import (
    ChatChunk,
    ChatCompletion,
    ChatMessageRequest,
    HotListData,
    SearchData,
)

DATA_BASE_URL = "https://developer.zhihu.com"


class DataClient:
    """Client for Zhihu Data Open API.

    Uses Bearer token + X-Request-Timestamp for every request.
    """

    def __init__(self, bearer_token: str, timeout: float = 30.0):
        self._bearer_token = bearer_token
        self._base = BaseClient(base_url=DATA_BASE_URL, timeout=timeout)

    @classmethod
    def from_settings(cls, settings):
        """Create client from a Settings instance."""
        return cls(bearer_token=settings.zhihu_bear_token)

    # ── auth helpers ──────────────────────────────────────

    def _auth_headers(self) -> dict[str, str]:
        return get_data_headers(self._bearer_token)

    def _get(self, path: str, params: dict[str, Any] | None = None) -> httpx.Response:
        return self._base._get(path, params=params, headers=self._auth_headers())

    def _post(self, path: str, json: dict[str, Any] | None = None) -> httpx.Response:
        return self._base._post(path, json=json, headers=self._auth_headers())

    # ── API methods ───────────────────────────────────────

    def hot_list(self, limit: int = 30) -> DataResponse[HotListData]:
        """Get current Zhihu hot list."""
        resp = self._get("/api/v1/content/hot_list", params={"Limit": limit})
        data = resp.json()
        if data.get("Code") != 0:
            raise ZhihuAPIError(
                data.get("Message", "Unknown error"),
                error_code=data.get("Code"),
            )
        return DataResponse[HotListData](**data)

    def global_search(self, query: str, count: int = 10) -> DataResponse[SearchData]:
        """Search across all Zhihu content."""
        resp = self._get("/api/v1/content/global_search", params={
            "Query": query,
            "Count": count,
        })
        data = resp.json()
        if data.get("Code") != 0:
            raise ZhihuAPIError(
                data.get("Message", "Unknown error"),
                error_code=data.get("Code"),
            )
        return DataResponse[SearchData](**data)

    def zhihu_search(self, query: str, count: int = 10) -> DataResponse[SearchData]:
        """Search within Zhihu content only."""
        resp = self._get("/api/v1/content/zhihu_search", params={
            "Query": query,
            "Count": count,
        })
        data = resp.json()
        if data.get("Code") != 0:
            raise ZhihuAPIError(
                data.get("Message", "Unknown error"),
                error_code=data.get("Code"),
            )
        return DataResponse[SearchData](**data)

    def chat(
        self,
        model: str,
        messages: list[ChatMessageRequest],
        stream: bool = False,
    ) -> ChatCompletion:
        """Non-streaming chat completion via Zhihu Zhida API.

        Args:
            model: One of zhida-fast-1p5, zhida-thinking-1p5, zhida-agent
            messages: List of chat messages with role and content
            stream: If True, returns first chunk only (use chat_stream for full stream)
        """
        body = {
            "model": model,
            "messages": [m.model_dump() for m in messages],
            "stream": stream,
        }
        resp = self._post("/v1/chat/completions", json=body)
        data = resp.json()
        if "error" in data:
            err = data["error"]
            raise ZhihuAPIError(
                err.get("message", "Chat error"),
                error_code=err.get("code", ""),
            )
        return ChatCompletion(**data)

    def chat_stream(
        self,
        model: str,
        messages: list[ChatMessageRequest],
    ) -> Generator[ChatChunk, None, None]:
        """Streaming chat completion via Zhihu Zhida API.

        Sends a POST request and parses the SSE response line-by-line.
        Yields ChatChunk objects. Handles : keep-alive heartbeats and
        [DONE] termination. Propagates stream errors via ZhihuAPIError.
        """
        body = {
            "model": model,
            "messages": [m.model_dump() for m in messages],
            "stream": True,
        }
        headers = {**self._auth_headers(), "Accept": "text/event-stream"}

        resp = self._base._stream(
            "POST",
            "/v1/chat/completions",
            json=body,
            headers=headers,
        )

        for line in resp.text.splitlines():
            line = line.strip()
            if not line.startswith("data: "):
                continue
            payload = line[6:]  # strip "data: " prefix
            if payload == "[DONE]":
                break
            try:
                chunk_data = json.loads(payload)
            except json.JSONDecodeError:
                continue  # skip malformed lines (e.g. keep-alive comments)

            chunk = ChatChunk(**chunk_data)

            # Propagate streaming error
            if chunk.error or any(
                c.finish_reason == "error" for c in chunk.choices if c.finish_reason
            ):
                err_info = chunk.error or {}
                raise ZhihuAPIError(
                    err_info.get("message", "Stream error"),
                    error_code=err_info.get("code", ""),
                )
            yield chunk

    def close(self):
        self._base.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
