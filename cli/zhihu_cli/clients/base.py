"""Base HTTP client with sync and async support, shared by all API families."""

from typing import Any

import httpx


class ZhihuAPIError(Exception):
    """Raised when the Zhihu API returns an error response."""

    def __init__(self, message: str, status_code: int | None = None, error_code: int | str | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code


class BaseClient:
    """Low-level httpx wrapper with error handling.

    Designed to be extended by API-family-specific clients.
    """

    def __init__(self, base_url: str, default_headers: dict[str, str] | None = None, timeout: float = 30.0):
        self._base_url = base_url.rstrip("/")
        self._default_headers = default_headers or {}
        self._client = httpx.Client(base_url=self._base_url, timeout=timeout)
        self._async_client: httpx.AsyncClient | None = None

    # ── sync ──────────────────────────────────────────────

    def _get(self, path: str, params: dict[str, Any] | None = None, headers: dict[str, str] | None = None) -> httpx.Response:
        return self._request("GET", path, params=params, headers=headers)

    def _post(self, path: str, json: dict[str, Any] | None = None, data: dict[str, Any] | None = None, headers: dict[str, str] | None = None) -> httpx.Response:
        return self._request("POST", path, json=json, data=data, headers=headers)

    def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        merged_headers = {**self._default_headers, **(headers or {})}
        resp = self._client.request(method, path, params=params, json=json, data=data, headers=merged_headers)
        try:
            resp.raise_for_status()
        except httpx.HTTPStatusError:
            # Pass through — caller inspects response body for API-level errors
            pass
        return resp

    # ── async (Flask-ready) ───────────────────────────────

    @property
    def _aclient(self) -> httpx.AsyncClient:
        if self._async_client is None:
            self._async_client = httpx.AsyncClient(base_url=self._base_url, timeout=30.0)
        return self._async_client

    async def _aget(self, path: str, params: dict[str, Any] | None = None, headers: dict[str, str] | None = None) -> httpx.Response:
        return await self._arequest("GET", path, params=params, headers=headers)

    async def _apost(self, path: str, json: dict[str, Any] | None = None, data: dict[str, Any] | None = None, headers: dict[str, str] | None = None) -> httpx.Response:
        return await self._arequest("POST", path, json=json, data=data, headers=headers)

    async def _arequest(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        merged_headers = {**self._default_headers, **(headers or {})}
        resp = await self._aclient.request(method, path, params=params, json=json, data=data, headers=merged_headers)
        resp.raise_for_status()
        return resp

    # ── streaming ──────────────────────────────────────────

    def _stream(
        self,
        method: str,
        path: str,
        json: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Send a request and return the raw response for SSE parsing.

        Uses a regular (non-streaming) request to retrieve the full SSE
        response body, which is then parsed line-by-line by the caller.
        This approach is compatible with HTTP mock libraries (pytest-httpx).
        """
        merged_headers = {**self._default_headers, **(headers or {})}
        resp = self._client.request(method, self._base_url + path, json=json, headers=merged_headers)
        resp.raise_for_status()
        return resp

    # ── cleanup ───────────────────────────────────────────

    def close(self):
        self._client.close()
        if self._async_client is not None:
            # Schedule async close — best-effort for sync contexts
            import asyncio
            try:
                loop = asyncio.get_running_loop()
                loop.create_task(self._async_client.aclose())
            except RuntimeError:
                pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
