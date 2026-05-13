from __future__ import annotations

import json
import re
import time
from typing import Any

import requests

from .chat_gateway import ChatGatewayError, generate_community_headers
from .config import Settings

DATA_BASE_URL = "https://developer.zhihu.com"
OPENAPI_BASE_URL = "https://openapi.zhihu.com"
DEFAULT_RING_ID = "2029619126742656657"
DEFAULT_RING_NAME = "黑客松脑洞补给站"

CHAT_SCENES = {"knowledge-castle", "friend-castle", "circle-garden"}
AVAILABLE_TOOLS = {
    "hot_list": {"limit": "int, optional, 1-30"},
    "web_search": {"query": "string", "count": "int, optional, 1-20"},
    "zhihu_search": {"query": "string", "count": "int, optional, 1-10"},
    "zhihu_answer": {"question": "string"},
    "get_user_info": {},
    "get_fans_list": {"page": "int, optional, default 0", "per_page": "int, optional, 1-20"},
    "get_community": {
        "ring_id": "string, optional",
        "page_num": "int, optional",
        "page_size": "int, optional, 1-50",
    },
    "publish_thinking": {
        "ring_id": "string, optional",
        "title": "string, optional",
        "content": "string",
        "image_urls": "array[string], optional",
    },
}
SCENE_SUGGESTION_HINTS = {
    "knowledge-castle": "用户在我的知识城堡，常见需求包括知乎热榜、热点摘要、知乎搜索、全网搜索、直答问答。",
    "friend-castle": "用户在好友城堡，常见需求包括搜索资料、直答问题、查看粉丝列表。",
    "circle-garden": "用户在圈子花园，常见需求包括查询指定圈子列表、阅读圈子动态、发布想法，也可以使用搜索和直答。",
}


class ZhihuDataApi:
    def __init__(self, access_secret: str, timeout: float = 30.0):
        self.access_secret = access_secret
        self.timeout = timeout

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.access_secret}",
            "X-Request-Timestamp": str(int(time.time())),
            "Content-Type": "application/json",
        }

    def _get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        try:
            response = requests.get(
                f"{DATA_BASE_URL}{path}",
                headers=self._headers(),
                params=params,
                timeout=self.timeout,
            )
            data = response.json()
        except (requests.RequestException, ValueError) as exc:
            raise ChatGatewayError("Data API request failed", status_code=502) from exc

        if response.status_code >= 400 or data.get("Code") != 0:
            raise ChatGatewayError(data.get("Message", "Data API request failed"), status_code=502)
        return data.get("Data") or {}

    def hot_list(self, limit: int = 10) -> dict[str, Any]:
        return self._get("/api/v1/content/hot_list", {"Limit": _clamp_int(limit, 1, 30, 10)})

    def web_search(self, query: str, count: int = 5) -> dict[str, Any]:
        return self._get(
            "/api/v1/content/global_search",
            {"Query": query, "Count": _clamp_int(count, 1, 20, 5)},
        )

    def zhihu_search(self, query: str, count: int = 5) -> dict[str, Any]:
        return self._get(
            "/api/v1/content/zhihu_search",
            {"Query": query, "Count": _clamp_int(count, 1, 10, 5)},
        )

    def chat_completion(self, model: str, messages: list[dict[str, str]]) -> dict[str, Any]:
        try:
            response = requests.post(
                f"{DATA_BASE_URL}/v1/chat/completions",
                headers=self._headers(),
                json={"model": model, "messages": messages, "stream": False},
                timeout=self.timeout,
            )
            data = response.json()
        except (requests.RequestException, ValueError) as exc:
            raise ChatGatewayError("Data API chat request failed", status_code=502) from exc

        if response.status_code >= 400 or data.get("error"):
            error = data.get("error") or {}
            raise ChatGatewayError(error.get("message", "LLM request failed"), status_code=502)
        return data


class IntentLLMClient:
    def __init__(self, api_key: str, api_base: str, model: str, timeout: float = 30.0):
        self.api_key = api_key
        self.api_base = api_base.rstrip("/")
        self.model = model
        self.timeout = timeout

    def chat_completion(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        if not self.api_key or not self.api_base:
            raise ChatGatewayError("LLM API is not configured", status_code=503)

        if _uses_anthropic_messages_api(self.api_base):
            return self._anthropic_messages_completion(messages)

        try:
            response = requests.post(
                _chat_completions_url(self.api_base),
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={"model": self.model, "messages": messages, "stream": False},
                timeout=self.timeout,
            )
            data = response.json()
        except (requests.RequestException, ValueError) as exc:
            raise ChatGatewayError("LLM request failed", status_code=502) from exc

        if response.status_code >= 400 or data.get("error"):
            error = data.get("error") if isinstance(data.get("error"), dict) else {}
            raise ChatGatewayError(error.get("message", "LLM request failed"), status_code=502)
        return data

    def _anthropic_messages_completion(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        system, user_messages = _split_anthropic_messages(messages)
        try:
            response = requests.post(
                _anthropic_messages_url(self.api_base),
                headers={
                    "Content-Type": "application/json",
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                },
                json={
                    "model": self.model,
                    "max_tokens": 40960,
                    "messages": user_messages,
                    **({"system": system} if system else {}),
                },
                timeout=self.timeout,
            )
            data = response.json()
        except (requests.RequestException, ValueError) as exc:
            raise ChatGatewayError("LLM request failed", status_code=502) from exc

        if response.status_code >= 400 or data.get("error"):
            error = data.get("error") if isinstance(data.get("error"), dict) else {}
            raise ChatGatewayError(error.get("message", "LLM request failed"), status_code=502)

        text = _extract_anthropic_text(data)
        return {"choices": [{"message": {"content": text}}]}


class ZhihuCommunityApi:
    def __init__(self, app_key: str, app_secret: str, timeout: float = 30.0):
        self.app_key = app_key
        self.app_secret = app_secret
        self.timeout = timeout

    def _headers(self) -> dict[str, str]:
        return generate_community_headers(self.app_key, self.app_secret)

    def get_community(self, ring_id: str, page_num: int = 1, page_size: int = 10) -> dict[str, Any]:
        response = requests.get(
            f"{OPENAPI_BASE_URL}/openapi/ring/detail",
            headers=self._headers(),
            params={
                "ring_id": ring_id or DEFAULT_RING_ID,
                "page_num": _clamp_int(page_num, 1, 100, 1),
                "page_size": _clamp_int(page_size, 1, 50, 10),
            },
            timeout=self.timeout,
        )
        data = response.json()
        if response.status_code >= 400 or data.get("status") != 0:
            raise ChatGatewayError(data.get("msg", "Community API request failed"), status_code=502)
        return data.get("data") or {}

    def publish_thinking(
        self,
        ring_id: str,
        content: str,
        title: str = "",
        image_urls: list[str] | None = None,
    ) -> dict[str, Any]:
        if not content.strip():
            raise ChatGatewayError("content is required", status_code=400)
        response = requests.post(
            f"{OPENAPI_BASE_URL}/openapi/publish/pin",
            headers={**self._headers(), "Content-Type": "application/json"},
            json={
                "ring_id": ring_id or DEFAULT_RING_ID,
                "content": content.strip(),
                "title": title.strip(),
                "image_urls": image_urls or [],
            },
            timeout=self.timeout,
        )
        data = response.json()
        if response.status_code >= 400 or data.get("status") != 0:
            raise ChatGatewayError(data.get("msg", "Publish thinking failed"), status_code=502)
        return data.get("data") or {}


class ZhihuOAuthApi:
    def __init__(self, access_token: str, timeout: float = 30.0):
        self.access_token = access_token
        self.timeout = timeout

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.access_token}"}

    def get_user_info(self) -> dict[str, Any]:
        response = requests.get(f"{OPENAPI_BASE_URL}/user", headers=self._headers(), timeout=self.timeout)
        data = response.json()
        if response.status_code >= 400 or data.get("code"):
            raise ChatGatewayError(str(data.get("data", "OAuth API request failed")), status_code=502)
        return data

    def get_fans_list(self, page: int = 0, per_page: int = 10) -> list[dict[str, Any]]:
        response = requests.get(
            f"{OPENAPI_BASE_URL}/user/followers",
            headers=self._headers(),
            params={"page": max(0, int(page)), "per_page": _clamp_int(per_page, 1, 20, 10)},
            timeout=self.timeout,
        )
        data = response.json()
        if response.status_code >= 400 or (isinstance(data, dict) and data.get("code")):
            message = data.get("data", "OAuth API request failed") if isinstance(data, dict) else "OAuth API request failed"
            raise ChatGatewayError(str(message), status_code=502)
        return data if isinstance(data, list) else []


def run_intent_agent(settings: Settings, session_state: dict[str, Any], scene: str, message: str) -> dict[str, Any]:
    if scene not in CHAT_SCENES:
        raise ChatGatewayError("Unsupported chat scene", status_code=400)
    if not message.strip():
        raise ChatGatewayError("message is required", status_code=400)

    plan = _extract_plan(settings, scene, message)
    tool = _normalize_tool_for_scene(scene, str(plan.get("tool") or ""))
    params = plan.get("params") if isinstance(plan.get("params"), dict) else {}
    result = _call_tool(settings, session_state, scene, tool, params, message)
    raw_reply = _format_tool_reply(tool, result)
    reply = _polish_reply(settings, scene, message, tool, params, result, raw_reply)

    return {
        "scene": scene,
        "intent": tool,
        "params": params,
        "reply": reply,
        "suggestions": _suggestions_for(scene, tool),
        "data": result,
        "raw_reply": raw_reply,
    }


def _extract_plan(settings: Settings, scene: str, message: str) -> dict[str, Any]:
    if settings.llm_api_key and settings.llm_api_base:
        try:
            return _extract_plan_with_llm(settings, scene, message)
        except ChatGatewayError:
            pass
    return _fallback_plan(scene, message)


def _extract_plan_with_llm(settings: Settings, scene: str, message: str) -> dict[str, Any]:
    llm = IntentLLMClient(
        api_key=settings.llm_api_key,
        api_base=settings.llm_api_base,
        model=settings.llm_model,
        timeout=20,
    )
    system = (
        "你是知乎开放接口意图识别器。只输出 JSON，不要输出 Markdown。"
        "JSON 格式为 {\"tool\":\"工具名\",\"params\":{...}}。"
        "可以从所有 allowed_tools 中选择最合适的工具；scene 只是用户所在页面，不是工具限制。"
        "参数缺失时用合理默认值。"
        "发布内容必须用户明确表达发布、发帖、同步到圈子时才选择 publish_thinking。"
    )
    user = json.dumps(
        {
            "scene": scene,
            "scene_hint": SCENE_SUGGESTION_HINTS.get(scene, ""),
            "allowed_tools": AVAILABLE_TOOLS,
            "default_ring": {"ring_id": DEFAULT_RING_ID, "ring_name": DEFAULT_RING_NAME},
            "message": message,
        },
        ensure_ascii=False,
    )
    completion = llm.chat_completion(
        [{"role": "system", "content": system}, {"role": "user", "content": user}],
    )
    content = ""
    choices = completion.get("choices") or []
    if choices:
        content = ((choices[0].get("message") or {}).get("content") or "").strip()
    parsed = _parse_json_object(content)
    if not isinstance(parsed, dict):
        raise ChatGatewayError("Invalid LLM intent response", status_code=502)
    return parsed


def _chat_completions_url(api_base: str) -> str:
    base = api_base.rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    return f"{base}/chat/completions"


def _uses_anthropic_messages_api(api_base: str) -> bool:
    base = api_base.rstrip("/")
    return base.endswith("/messages") or base.endswith("/coding/v1")


def _anthropic_messages_url(api_base: str) -> str:
    base = api_base.rstrip("/")
    if base.endswith("/messages"):
        return base
    return f"{base}/messages"


def _split_anthropic_messages(messages: list[dict[str, str]]) -> tuple[str, list[dict[str, str]]]:
    system_parts: list[str] = []
    user_messages: list[dict[str, str]] = []
    for message in messages:
        role = message.get("role", "user")
        content = str(message.get("content", ""))
        if role == "system":
            system_parts.append(content)
        elif role in {"user", "assistant"}:
            user_messages.append({"role": role, "content": content})
        else:
            user_messages.append({"role": "user", "content": content})

    if not user_messages:
        user_messages.append({"role": "user", "content": ""})

    return "\n\n".join(part for part in system_parts if part), user_messages


def _extract_anthropic_text(data: dict[str, Any]) -> str:
    blocks = data.get("content")
    if not isinstance(blocks, list):
        return ""

    parts = []
    for block in blocks:
        if isinstance(block, dict) and block.get("type", "text") == "text":
            parts.append(str(block.get("text", "")))
    return "".join(parts)


def _fallback_plan(scene: str, message: str) -> dict[str, Any]:
    text = message.strip()
    if any(word in text for word in ("发布", "发帖", "发一条", "同步到圈子", "发到圈子")):
        return {"tool": "publish_thinking", "params": {"content": text, "ring_id": DEFAULT_RING_ID}}
    if any(word in text for word in ("圈子", "花园", "动态", "帖子")):
        return {"tool": "get_community", "params": {"ring_id": DEFAULT_RING_ID, "page_size": 10}}
    if any(word in text for word in ("粉丝", "关注者", "好友")):
        return {"tool": "get_fans_list", "params": {"page": 0, "per_page": 10}}
    if any(word in text for word in ("热榜", "热点", "热门")):
        return {"tool": "hot_list", "params": {"limit": 10}}
    if any(word in text for word in ("个人信息", "我的资料", "我是谁", "用户信息")):
        return {"tool": "get_user_info", "params": {}}
    query = _strip_search_words(text)
    if "全网" in text or "网页" in text:
        return {"tool": "web_search", "params": {"query": query, "count": 5}}
    if "搜索" in text or "知乎" in text:
        return {"tool": "zhihu_search", "params": {"query": query, "count": 5}}
    return {"tool": "zhihu_answer", "params": {"question": text}}


def _call_tool(
    settings: Settings,
    session_state: dict[str, Any],
    scene: str,
    tool: str,
    params: dict[str, Any],
    message: str,
) -> Any:
    if tool in {"hot_list", "web_search", "zhihu_search", "zhihu_answer"}:
        if tool == "zhihu_answer" and settings.llm_api_key and settings.llm_api_base:
            completion = IntentLLMClient(
                settings.llm_api_key,
                settings.llm_api_base,
                settings.llm_model,
            ).chat_completion(
                [
                    {
                        "role": "system",
                        "content": "你是吟游诗人的直答助手。用中文直接回答用户问题，简洁但有信息量。",
                    },
                    {"role": "user", "content": str(params.get("question") or message)},
                ]
            )
            return {"answer": _completion_text(completion), "raw": completion}

        if not settings.data_access_secret:
            raise ChatGatewayError("Data API access secret is not configured", status_code=503)
        data_api = ZhihuDataApi(settings.data_access_secret)
        if tool == "hot_list":
            return data_api.hot_list(int(params.get("limit") or 10))
        if tool == "web_search":
            return data_api.web_search(str(params.get("query") or message), int(params.get("count") or 5))
        if tool == "zhihu_search":
            return data_api.zhihu_search(str(params.get("query") or message), int(params.get("count") or 5))
        completion = data_api.chat_completion(
            settings.intent_llm_model,
            [{"role": "user", "content": str(params.get("question") or message)}],
        )
        return {"answer": _completion_text(completion), "raw": completion}

    if tool in {"get_community", "publish_thinking"}:
        if not settings.community_app_key or not settings.community_app_secret:
            raise ChatGatewayError("Community API credentials are not configured", status_code=503)
        community_api = ZhihuCommunityApi(settings.community_app_key, settings.community_app_secret)
        if tool == "get_community":
            return community_api.get_community(
                str(params.get("ring_id") or DEFAULT_RING_ID),
                int(params.get("page_num") or 1),
                int(params.get("page_size") or 10),
            )
        image_urls = params.get("image_urls") if isinstance(params.get("image_urls"), list) else []
        return community_api.publish_thinking(
            str(params.get("ring_id") or DEFAULT_RING_ID),
            str(params.get("content") or message),
            str(params.get("title") or ""),
            [str(url) for url in image_urls],
        )

    if tool in {"get_user_info", "get_fans_list"}:
        oauth_api = ZhihuOAuthApi(_require_oauth_access_token(session_state))
        if tool == "get_user_info":
            return oauth_api.get_user_info()
        return oauth_api.get_fans_list(int(params.get("page") or 0), int(params.get("per_page") or 10))

    raise ChatGatewayError("Unsupported intent", status_code=400)


def _format_tool_reply(tool: str, result: Any) -> str:
    if tool == "hot_list":
        items = (result.get("Items") or [])[:5]
        lines = [f"{index}. {item.get('Title', '')}" for index, item in enumerate(items, start=1)]
        return "知乎热榜：\n" + "\n".join(lines)
    if tool in {"web_search", "zhihu_search"}:
        items = (result.get("Items") or [])[:5]
        lines = [
            f"{index}. {item.get('Title', '')} - {item.get('AuthorName', '知乎用户')}"
            for index, item in enumerate(items, start=1)
        ]
        return "搜索结果：\n" + "\n".join(lines)
    if tool == "zhihu_answer":
        return str(result.get("answer") or "直答接口没有返回内容。")
    if tool == "get_user_info":
        return f"当前知乎用户：{result.get('fullname', '知乎用户')}\n{result.get('headline', '')}"
    if tool == "get_fans_list":
        if not result:
            return "暂时没有读取到粉丝列表。"
        lines = [f"{index}. {item.get('fullname', '知乎用户')}" for index, item in enumerate(result[:10], start=1)]
        return "你的粉丝列表：\n" + "\n".join(lines)
    if tool == "get_community":
        ring = result.get("ring_info") or {}
        contents = (result.get("contents") or [])[:5]
        lines = [f"{index}. {item.get('title') or item.get('content', '')[:30]}" for index, item in enumerate(contents, start=1)]
        return f"{ring.get('ring_name', DEFAULT_RING_NAME)} 最新动态：\n" + "\n".join(lines)
    if tool == "publish_thinking":
        token = result.get("content_token", "")
        return f"想法已发布成功。content_token: {token}" if token else "想法已发布成功。"
    return "已完成请求。"


def _polish_reply(
    settings: Settings,
    scene: str,
    message: str,
    tool: str,
    params: dict[str, Any],
    result: Any,
    raw_reply: str,
) -> str:
    if not settings.llm_api_key or not settings.llm_api_base:
        return raw_reply

    llm = IntentLLMClient(settings.llm_api_key, settings.llm_api_base, settings.llm_model, timeout=20)
    system = (
        "你是吟游诗人的回复润色器。基于工具调用结果，用中文给用户一段自然、简洁、可读的回复。"
        "不要编造工具结果中没有的数据；保留重要标题、作者、链接或 token。"
        "如果结果是列表，最多展示 5 条；如果是发布成功，明确告诉用户已完成。"
    )
    payload = {
        "scene": scene,
        "user_message": message,
        "tool": tool,
        "params": params,
        "raw_reply": raw_reply,
        "tool_result": result,
    }
    try:
        completion = llm.chat_completion(
            [
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False, default=str)},
            ]
        )
    except ChatGatewayError:
        return raw_reply

    polished = _completion_text(completion)
    return polished or raw_reply


def _suggestions_for(scene: str, tool: str) -> list[str]:
    if scene == "knowledge-castle":
        return ["看看知乎热榜", "在知乎搜索 AI Agent", "查询黑客松脑洞补给站"]
    if scene == "friend-castle":
        return ["在知乎搜索 AI Agent", "直答：怎么做一个好玩的 Agent", "查看我的粉丝"]
    if tool == "publish_thinking":
        return ["查看圈子最新动态", "再发布一条想法", "看看黑客松脑洞补给站"]
    return ["查看黑客松脑洞补给站", "发布一条想法", "知乎搜索圈子运营"]


def _normalize_tool_for_scene(scene: str, tool: str) -> str:
    if tool in AVAILABLE_TOOLS:
        return tool
    if scene == "circle-garden":
        return "get_community"
    if scene == "friend-castle":
        return "zhihu_search"
    return "hot_list"


def _completion_text(completion: dict[str, Any]) -> str:
    choices = completion.get("choices") or []
    if not choices:
        return ""
    return ((choices[0].get("message") or {}).get("content") or "").strip()


def _parse_json_object(text: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.S)
        if not match:
            return None
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            return None


def _strip_search_words(text: str) -> str:
    query = text.strip()
    for word in ("帮我", "请", "搜索", "查一下", "查询", "知乎", "全网", "网页"):
        query = query.replace(word, "")
    return query.strip(" ：:，,。") or text.strip()


def _require_oauth_access_token(session_state: dict[str, Any]) -> str:
    token = ((session_state.get("oauth") or {}).get("access_token") or "").strip()
    if not token:
        raise ChatGatewayError("Zhihu OAuth login is required for this action", status_code=401)
    return token


def _clamp_int(value: Any, minimum: int, maximum: int, default: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return min(max(number, minimum), maximum)
