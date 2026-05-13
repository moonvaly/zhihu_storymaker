from __future__ import annotations

import base64
import hashlib
import hmac
import time
import uuid
from typing import Any

import requests

from .config import Settings

CHAT_SCENES = {
    "knowledge-castle": {
        "title": "我的知识城堡",
        "intro": "欢迎回到你的知识城堡。你可以整理灵感、检索资料，或让我帮你总结一段内容。",
        "reply": "我会先帮你把信息整理成清晰的知识条目。你可以继续发来资料、问题或想沉淀的观点。",
        "suggestions": ["帮我总结这段内容", "给我列一个学习计划", "把这些想法整理成卡片"],
    },
    "friend-castle": {
        "title": "好友城堡",
        "intro": "这里是好友城堡。你可以问我如何发现同好、整理互动话题，或准备分享内容。",
        "reply": "我可以帮你把交流目标变成更自然的话题，也能整理适合分享给好友的内容。",
        "suggestions": ["帮我设计一个破冰话题", "整理一段分享给好友的话", "推荐一个互动问题"],
    },
    "circle-garden": {
        "title": "圈子花园",
        "intro": "圈子花园适合沉淀讨论。你可以让我帮你构思发帖、整理观点或生成讨论问题。",
        "reply": "我会把你的想法整理成适合圈子讨论的表达，并补充几个可以引发回复的问题。",
        "suggestions": ["帮我写一条圈子发帖", "把观点整理成讨论提纲", "生成三个讨论问题"],
    },
}

STORY_LABEL_KEYWORDS = ("脑洞", "悬疑")
STORY_LIST_URL = "https://openapi.zhihu.com/openapi/hackathon_story/list"
STORY_DETAIL_URL = "https://openapi.zhihu.com/openapi/hackathon_story/detail"


class ChatGatewayError(RuntimeError):
    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def require_authenticated(session_state: dict[str, Any]) -> None:
    if not session_state.get("oauth") and not session_state.get("password_auth"):
        raise ChatGatewayError("Authentication required", status_code=401)


def get_story_list(settings: Settings) -> list[dict[str, Any]]:
    headers = generate_community_headers(
        app_key=settings.community_app_key,
        app_secret=settings.community_app_secret,
    )
    try:
        response = requests.get(
            STORY_LIST_URL,
            headers=headers,
            timeout=20,
        )
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise ChatGatewayError("Failed to fetch story list", status_code=502) from exc

    if response.status_code >= 400 or data.get("status") != 0:
        raise ChatGatewayError(data.get("msg", "Failed to fetch story list"), status_code=502)

    stories = []
    for story in data.get("data") or []:
        labels = _normalize_labels(story.get("labels", []))
        if not _is_supported_story(labels):
            continue

        story_item = {
            "work_id": str(story.get("work_id", "")),
            "title": story.get("title", ""),
            "artwork": story.get("artwork", ""),
            "tab_artwork": story.get("tab_artwork", ""),
            "description": story.get("description", ""),
            "labels": labels,
            "author_name": "",
            "author_avatar": "",
        }

        if story_item["work_id"]:
            detail = get_story_detail(settings, story_item["work_id"], headers=headers)
            story_item["author_name"] = detail.get("author_name", "")
            story_item["author_avatar"] = detail.get("author_avatar", "")
            if detail.get("labels"):
                story_item["labels"] = _normalize_labels(detail["labels"])

        stories.append(story_item)

    return stories


def get_story_detail(
    settings: Settings,
    work_id: str,
    *,
    headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    try:
        response = requests.get(
            STORY_DETAIL_URL,
            headers=headers
            or generate_community_headers(
                app_key=settings.community_app_key,
                app_secret=settings.community_app_secret,
            ),
            params={"work_id": work_id},
            timeout=20,
        )
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise ChatGatewayError("Failed to fetch story detail", status_code=502) from exc

    if response.status_code >= 400 or data.get("status") != 0:
        raise ChatGatewayError(data.get("msg", "Failed to fetch story detail"), status_code=502)

    detail = data.get("data") or {}
    if not isinstance(detail, dict):
        raise ChatGatewayError("Invalid story detail response", status_code=502)

    return detail


def _normalize_labels(labels: Any) -> list[str]:
    if not isinstance(labels, list):
        return []
    return [str(label) for label in labels if str(label).strip()]


def _is_supported_story(labels: list[str]) -> bool:
    return any(keyword in label for label in labels for keyword in STORY_LABEL_KEYWORDS)


def generate_community_headers(app_key: str, app_secret: str, extra_info: str = "") -> dict[str, str]:
    timestamp = int(time.time())
    log_id = str(uuid.uuid4())
    sign_string = f"app_key:{app_key}|ts:{timestamp}|logid:{log_id}|extra_info:{extra_info}"
    digest = hmac.new(app_secret.encode("utf-8"), sign_string.encode("utf-8"), hashlib.sha256)

    return {
        "X-App-Key": app_key,
        "X-Timestamp": str(timestamp),
        "X-Log-Id": log_id,
        "X-Sign": base64.b64encode(digest.digest()).decode("utf-8"),
        "X-Extra-Info": extra_info,
    }


def mock_chat_reply(scene: str, message: str) -> dict[str, Any]:
    scene_config = CHAT_SCENES.get(scene)
    if not scene_config:
        raise ChatGatewayError("Unsupported chat scene", status_code=400)

    if not message.strip():
        raise ChatGatewayError("message is required", status_code=400)

    return {
        "scene": scene,
        "intent": "mock",
        "reply": f"{scene_config['reply']}\n\n你刚才提到：「{message.strip()}」",
        "suggestions": scene_config["suggestions"],
    }


class StoryGameClient:
    def __init__(self, base_url: str, timeout: float = 60.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def create_game(self, work_id: str) -> dict[str, Any]:
        return self._request("POST", "/api/games", json={"work_id": work_id}, expected=(201,))

    def get_game(self, game_id: str) -> dict[str, Any]:
        return self._request("GET", f"/api/games/{game_id}", expected=(200,))

    def get_conversations(self, game_id: str) -> dict[str, Any]:
        return self._request("GET", f"/api/games/{game_id}/conversations", expected=(200,))

    def interact(
        self,
        game_id: str,
        *,
        user_input: str | None = None,
        choice_id: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        if user_input:
            payload["input"] = user_input
        if choice_id:
            payload["choice_id"] = choice_id
        return self._request("POST", f"/api/games/{game_id}/interact", json=payload, expected=(200,))

    def _request(
        self,
        method: str,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        expected: tuple[int, ...],
    ) -> dict[str, Any]:
        try:
            response = requests.request(
                method,
                f"{self.base_url}{path}",
                json=json,
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise ChatGatewayError("Story game service is unavailable", status_code=502) from exc

        data = response.json() if response.content else {}
        if response.status_code not in expected:
            message = data.get("error") if isinstance(data, dict) else None
            raise ChatGatewayError(message or "Story game service error", status_code=502)

        if not isinstance(data, dict):
            raise ChatGatewayError("Invalid story game response", status_code=502)

        return data


def normalize_story_start(result: dict[str, Any], work_id: str) -> dict[str, Any]:
    initial_scene = result.get("initial_scene") or result.get("current_scene") or {}
    messages = [
        {
            "role": "assistant",
            "content": initial_scene.get("content", ""),
        }
    ] if initial_scene.get("content") else []
    attribution = result.get("attribution", "")
    return {
        "work_id": work_id,
        "game_id": result.get("game_id"),
        "attribution": attribution,
        "scene": initial_scene,
        "messages": _with_attribution_message(messages, attribution),
        "choices": initial_scene.get("choices", []),
    }


def normalize_story_game(info: dict[str, Any], conversations: dict[str, Any], work_id: str) -> dict[str, Any]:
    current_scene = info.get("current_scene") or {}
    attribution = info.get("attribution", "")
    messages = [
        {
            "role": "assistant" if item.get("role") == "system" else item.get("role", "assistant"),
            "content": item.get("content", ""),
        }
        for item in conversations.get("messages", [])
        if item.get("content")
    ]
    return {
        "work_id": work_id,
        "game_id": info.get("game_id"),
        "attribution": attribution,
        "scene": current_scene,
        "messages": _with_attribution_message(messages, attribution),
        "choices": current_scene.get("choices", []),
    }


def normalize_story_interaction(game_id: str, result: dict[str, Any]) -> dict[str, Any]:
    narrative = result.get("narrative", "")
    return {
        "game_id": game_id,
        "narrative": narrative,
        "choices": result.get("choices", []),
        "is_ending": bool(result.get("is_ending", False)),
        "messages": [
            {
                "role": "assistant",
                "content": narrative,
            }
        ]
        if narrative
        else [],
    }


def _with_attribution_message(messages: list[dict[str, Any]], attribution: str) -> list[dict[str, Any]]:
    if not attribution:
        return messages

    first_content = str(messages[0].get("content", "")) if messages else ""
    if attribution in first_content:
        return messages

    return [{"role": "assistant", "content": attribution}, *messages]
