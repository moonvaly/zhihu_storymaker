"""Community API client — HMAC-SHA256 authentication.

Endpoints:
  - GET  /openapi/ring/detail           → ring_detail()
  - GET  /openapi/hackathon_story/list   → story_list()
  - GET  /openapi/hackathon_story/detail → story_detail()
  - POST /openapi/publish/pin            → publish_pin()
"""

from typing import Any

import httpx

from zhihu_cli.auth.community import generate_sign
from zhihu_cli.clients.base import BaseClient, ZhihuAPIError
from zhihu_cli.models.common import CommunityResponse
from zhihu_cli.models.community import (
    PublishedPin,
    RingDetail,
    StoryDetail,
    StorySummary,
)

COMMUNITY_BASE_URL = "https://openapi.zhihu.com"


class CommunityClient:
    """Client for Zhihu Community Open API.

    Uses HMAC-SHA256 signature for every request.
    """

    def __init__(self, app_key: str, app_secret: str, timeout: float = 30.0):
        self._app_key = app_key
        self._app_secret = app_secret
        self._base = BaseClient(base_url=COMMUNITY_BASE_URL, timeout=timeout)

    @classmethod
    def from_settings(cls, settings):
        """Create client from a Settings instance."""
        return cls(app_key=settings.app_key, app_secret=settings.app_secret)

    # ── auth helpers ──────────────────────────────────────

    def _auth_headers(self) -> dict[str, str]:
        return generate_sign(self._app_key, self._app_secret)

    def _get(self, path: str, params: dict[str, Any] | None = None) -> httpx.Response:
        return self._base._get(path, params=params, headers=self._auth_headers())

    def _post(self, path: str, json: dict[str, Any] | None = None) -> httpx.Response:
        headers = {**self._auth_headers(), "Content-Type": "application/json"}
        return self._base._post(path, json=json, headers=headers)

    # ── API methods ───────────────────────────────────────

    def ring_detail(
        self,
        ring_id: str,
        page_size: int = 20,
        page_num: int = 1,
    ) -> CommunityResponse[RingDetail]:
        """Get community ring detail and latest contents."""
        resp = self._get("/openapi/ring/detail", params={
            "ring_id": ring_id,
            "page_size": page_size,
            "page_num": page_num,
        })
        data = resp.json()
        if data.get("status") != 0:
            raise ZhihuAPIError(data.get("msg", "Unknown error"), error_code=data.get("status"))
        return CommunityResponse[RingDetail](**data)

    def story_list(self) -> CommunityResponse[list[StorySummary]]:
        """Get hackathon story summary list (2026 Hackathon)."""
        resp = self._get("/openapi/hackathon_story/list")
        data = resp.json()
        if data.get("status") != 0:
            raise ZhihuAPIError(data.get("msg", "Unknown error"), error_code=data.get("status"))
        return CommunityResponse[list[StorySummary]](**data)

    def story_detail(self, work_id: int) -> CommunityResponse[StoryDetail]:
        """Get hackathon story chapter detail by work_id."""
        resp = self._get("/openapi/hackathon_story/detail", params={"work_id": work_id})
        data = resp.json()
        if data.get("status") != 0:
            raise ZhihuAPIError(data.get("msg", "Unknown error"), error_code=data.get("status"))
        return CommunityResponse[StoryDetail](**data)

    def publish_pin(
        self,
        ring_id: str,
        content: str,
        title: str = "",
        image_urls: list[str] | None = None,
    ) -> CommunityResponse[PublishedPin]:
        """Publish a thought/pin to a community ring.

        Rate limit: 5 per hour.
        """
        body: dict[str, Any] = {
            "ring_id": ring_id,
            "content": content,
        }
        if title:
            body["title"] = title
        if image_urls:
            body["image_urls"] = image_urls

        resp = self._post("/openapi/publish/pin", json=body)
        data = resp.json()
        if data.get("status") != 0:
            raise ZhihuAPIError(data.get("msg", "Unknown error"), error_code=data.get("status"))
        return CommunityResponse[PublishedPin](**data)

    def close(self):
        self._base.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
