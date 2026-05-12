"""Pydantic models for Data API responses."""

from pydantic import BaseModel


class HotItem(BaseModel):
    Title: str
    Url: str
    ThumbnailUrl: str = ""
    Summary: str = ""


class HotListData(BaseModel):
    Total: int
    Items: list[HotItem]


class CommentInfo(BaseModel):
    Content: str


class SearchItem(BaseModel):
    Title: str
    ContentType: str
    ContentID: str
    ContentText: str
    Url: str
    CommentCount: int
    VoteUpCount: int
    AuthorName: str
    AuthorAvatar: str
    AuthorBadge: str = ""
    AuthorBadgeText: str = ""
    EditTime: int
    CommentInfoList: list[CommentInfo] | None = None
    AuthorityLevel: str = ""


class SearchData(BaseModel):
    HasMore: bool
    Items: list[SearchItem]
    SearchHashId: str = ""
    EmptyReason: str | None = None


class ChatMessageRequest(BaseModel):
    role: str
    content: str


class ChatChoiceMessage(BaseModel):
    role: str = "assistant"
    reasoning_content: str | None = None
    content: str | None = None


class ChatChoice(BaseModel):
    index: int = 0
    message: ChatChoiceMessage | None = None
    delta: ChatChoiceMessage | None = None
    finish_reason: str | None = None


class ChatUsage(BaseModel):
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None


class ChatCompletion(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: list[ChatChoice] = []
    usage: ChatUsage | None = None


class ChatChunk(BaseModel):
    id: str
    object: str = "chat.completion.chunk"
    created: int
    model: str
    choices: list[ChatChoice] = []
    error: dict | None = None
