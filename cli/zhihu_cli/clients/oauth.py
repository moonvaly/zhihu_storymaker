"""OAuth API client — standard OAuth 2.0 Bearer token.

Endpoints:
  - POST /access_token    → get_access_token()
  - GET  /user            → get_user_info()
  - GET  /user/followers  → get_followers()
"""

from typing import Any

from zhihu_cli.clients.base import BaseClient, ZhihuAPIError
from zhihu_cli.models.oauth import AccessToken, UserInfo

OAUTH_BASE_URL = "https://openapi.zhihu.com"


class OAuthClient:
    """Client for Zhihu OAuth 2.0 API."""

    def __init__(self, timeout: float = 30.0):
        self._base = BaseClient(base_url=OAUTH_BASE_URL, timeout=timeout)

    # ── helpers ───────────────────────────────────────────

    def _bearer_headers(self, access_token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {access_token}"}

    # ── API methods ───────────────────────────────────────

    def get_access_token(
        self,
        app_id: str,
        app_key: str,
        code: str,
        grant_type: str = "authorization_code",
        redirect_uri: str = "",
    ) -> AccessToken:
        """Exchange authorization_code for an access_token."""
        data = {
            "app_id": app_id,
            "app_key": app_key,
            "grant_type": grant_type,
            "redirect_uri": redirect_uri,
            "code": code,
        }
        resp = self._base._post(
            "/access_token",
            data=data,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        return AccessToken(**resp.json())

    def get_user_info(self, access_token: str) -> UserInfo:
        """Get current authorized user's profile."""
        resp = self._base._get("/user", headers=self._bearer_headers(access_token))
        data = resp.json()
        if "code" in data and data["code"] != 0:
            raise ZhihuAPIError(data.get("data", "OAuth error"), error_code=data.get("code"))
        return UserInfo(**data)

    def get_followers(
        self,
        access_token: str,
        page: int = 0,
        per_page: int = 10,
    ) -> list[UserInfo]:
        """Get current authorized user's followers list."""
        resp = self._base._get(
            "/user/followers",
            params={"page": page, "per_page": per_page},
            headers=self._bearer_headers(access_token),
        )
        data = resp.json()
        if isinstance(data, dict) and "code" in data:
            raise ZhihuAPIError(data.get("data", "OAuth error"), error_code=data.get("code"))
        return [UserInfo(**item) for item in data]

    def close(self):
        self._base.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
