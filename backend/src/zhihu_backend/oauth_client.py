from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests


class OAuthError(RuntimeError):
    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass(frozen=True)
class AccessToken:
    access_token: str
    token_type: str
    expires_in: int


class ZhihuOAuthClient:
    def __init__(
        self,
        access_token_url: str,
        user_url: str,
        timeout: float = 15.0,
    ):
        self.access_token_url = access_token_url
        self.user_url = user_url
        self.timeout = timeout

    def exchange_code(
        self,
        *,
        app_id: str,
        app_key: str,
        redirect_uri: str,
        code: str,
    ) -> AccessToken:
        response = requests.post(
            self.access_token_url,
            data={
                "app_id": app_id,
                "app_key": app_key,
                "grant_type": "authorization_code",
                "redirect_uri": redirect_uri,
                "code": code,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=self.timeout,
        )
        data = self._json(response)

        if response.status_code >= 400 or "access_token" not in data:
            raise OAuthError(self._error_message(data, "Failed to exchange OAuth code"))

        return AccessToken(
            access_token=str(data["access_token"]),
            token_type=str(data.get("token_type", "Bearer")),
            expires_in=int(data.get("expires_in", 3600)),
        )

    def get_user_info(self, access_token: str) -> dict[str, Any]:
        response = requests.get(
            self.user_url,
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=self.timeout,
        )
        data = self._json(response)

        if response.status_code >= 400 or (isinstance(data, dict) and data.get("code")):
            raise OAuthError(self._error_message(data, "Failed to fetch OAuth user"))

        if not isinstance(data, dict):
            raise OAuthError("Invalid OAuth user response")

        return data

    def _json(self, response: requests.Response) -> dict[str, Any]:
        try:
            data = response.json()
        except ValueError as exc:
            raise OAuthError("Invalid JSON response from Zhihu") from exc

        if not isinstance(data, dict):
            raise OAuthError("Unexpected response from Zhihu")

        return data

    def _error_message(self, data: dict[str, Any], fallback: str) -> str:
        message = data.get("data") or data.get("message") or data.get("error_description")
        return str(message or fallback)
