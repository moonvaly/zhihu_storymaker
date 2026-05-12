"""Pydantic models for Community API responses."""

from pydantic import BaseModel


class Comment(BaseModel):
    comment_id: int
    content: str
    author_name: str
    author_token: str
    like_count: int
    reply_count: int
    publish_time: int


class ContentPin(BaseModel):
    pin_id: int
    title: str = ""
    content: str
    author_name: str
    images: list[str] = []
    publish_time: int
    like_num: int
    comment_num: int
    fav_num: int
    share_num: int
    comments: list[Comment] = []


class RingInfo(BaseModel):
    ring_id: str
    ring_name: str
    ring_desc: str
    ring_avatar: str
    membership_num: int
    discussion_num: int


class RingDetail(BaseModel):
    ring_info: RingInfo
    contents: list[ContentPin] = []


class StorySummary(BaseModel):
    work_id: str
    title: str
    artwork: str = ""
    tab_artwork: str = ""
    description: str = ""
    labels: list[str] = []


class StoryDetail(BaseModel):
    work_id: str
    chapter_name: str
    author_avatar: str = ""
    author_name: str
    labels: list[str] = []
    introduction: str = ""
    content: str = ""


class PublishedPin(BaseModel):
    content_token: str
