"""Shared response envelope models for all API families."""

from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class CommunityResponse(BaseModel, Generic[T]):
    """Community API response wrapper: {status, msg, data}."""

    status: int
    msg: str
    data: T | None = None


class DataResponse(BaseModel, Generic[T]):
    """Data API response wrapper: {Code, Message, Data} (PascalCase)."""

    Code: int
    Message: str
    Data: T | None = None
