"""Pydantic models for OAuth API responses."""

from pydantic import BaseModel


class AccessToken(BaseModel):
    access_token: str
    token_type: str = "Bearer"
    expires_in: int


class UserInfo(BaseModel):
    uid: int | None = None
    hash_id: str = ""
    fullname: str = ""
    gender: str = ""
    headline: str = ""
    description: str = ""
    avatar_path: str = ""
    url: str = ""
    email: str = ""
    phone_no: str = ""


class OAuthError(BaseModel):
    code: int
    data: str = ""
