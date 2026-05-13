import json
from dataclasses import replace
from pathlib import Path
import hashlib

import pytest

from zhihu_backend import create_app
from zhihu_backend.chat_gateway import ChatGatewayError
from zhihu_backend.config import Settings
from zhihu_backend.intent_agent import (
    IntentLLMClient,
    _chat_completions_url,
    _extract_plan_with_llm,
    run_intent_agent,
)


@pytest.fixture()
def settings(tmp_path):
    users_file = tmp_path / "auth_users.txt"
    users_file.write_text(
        "test@example.com:123456:诗意的旅人\nother@example.com:123456:另一位旅人\n",
        encoding="utf-8",
    )

    return Settings(
        secret_key="test-secret",
        zhihu_app_id="app-id",
        zhihu_app_key="app-key",
        zhihu_redirect_uri="http://localhost:5050/api/oauth/callback",
        frontend_base_url="http://localhost:5173",
        cors_origins=["http://localhost:5173"],
        zhihu_authorize_url="https://openapi.zhihu.com/authorize",
        zhihu_access_token_url="https://openapi.zhihu.com/access_token",
        zhihu_user_url="https://openapi.zhihu.com/user",
        password_users_file=str(users_file),
        community_app_key="community-key",
        community_app_secret="community-secret",
        story_game_data_dir=str(tmp_path / "story_games"),
    )


@pytest.fixture()
def app(settings):
    app = create_app(settings)
    app.config.update(TESTING=True)
    return app


@pytest.fixture()
def client(app):
    return app.test_client()


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"ok": True}


def test_authorize_redirect(client):
    response = client.get("/api/oauth/authorize")

    assert response.status_code == 302
    location = response.headers["Location"]
    assert location.startswith("https://openapi.zhihu.com/authorize?")
    assert "app_id=app-id" in location
    assert "response_type=code" in location
    assert "redirect_uri=http%3A%2F%2Flocalhost%3A5050%2Fapi%2Foauth%2Fcallback" in location


def test_me_requires_session(client):
    response = client.get("/api/oauth/me")

    assert response.status_code == 401
    assert response.get_json() == {"authenticated": False}


def test_password_login_success(client):
    response = client.post(
        "/api/auth/password-login",
        json={"email": "test@example.com", "password": "123456"},
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "authenticated": True,
        "user": {
            "email": "test@example.com",
            "fullname": "诗意的旅人",
        },
    }

    me_response = client.get("/api/oauth/me")
    assert me_response.status_code == 200
    assert me_response.get_json()["provider"] == "password"


def test_password_login_failure(client):
    response = client.post(
        "/api/auth/password-login",
        json={"email": "test@example.com", "password": "wrong"},
    )

    assert response.status_code == 401
    assert response.get_json() == {"error": "Email login failed. Please use Zhihu login."}


def test_password_login_requires_fields(client):
    response = client.post("/api/auth/password-login", json={"email": ""})

    assert response.status_code == 400
    assert response.get_json() == {"error": "Please enter email and password"}


def test_password_login_missing_file(settings):
    missing_settings = Settings(
        secret_key=settings.secret_key,
        zhihu_app_id=settings.zhihu_app_id,
        zhihu_app_key=settings.zhihu_app_key,
        zhihu_redirect_uri=settings.zhihu_redirect_uri,
        frontend_base_url=settings.frontend_base_url,
        cors_origins=settings.cors_origins,
        zhihu_authorize_url=settings.zhihu_authorize_url,
        zhihu_access_token_url=settings.zhihu_access_token_url,
        zhihu_user_url=settings.zhihu_user_url,
        password_users_file="/tmp/does-not-exist-auth-users.txt",
    )
    app = create_app(missing_settings)
    app.config.update(TESTING=True)
    client = app.test_client()

    response = client.post(
        "/api/auth/password-login",
        json={"email": "test@example.com", "password": "123456"},
    )

    assert response.status_code == 503
    assert response.get_json() == {"error": "Password login is not configured"}


def test_callback_success_redirects_and_sets_session(client, monkeypatch):
    received_codes = []

    monkeypatch.setattr(
        "zhihu_backend.routes._complete_oauth_exchange",
        lambda code: received_codes.append(code)
        or {
            "user": {"uid": 1, "fullname": "知乎用户"},
            "expires_at": 123456,
        },
    )

    response = client.get("/api/oauth/callback?code=abc")

    assert response.status_code == 302
    assert response.headers["Location"] == "http://localhost:5173/oauth/callback?status=success"
    assert received_codes == ["abc"]


def test_callback_accepts_authorization_code(client, monkeypatch):
    received_codes = []

    monkeypatch.setattr(
        "zhihu_backend.routes._complete_oauth_exchange",
        lambda code: received_codes.append(code)
        or {
            "user": {"uid": 1, "fullname": "知乎用户"},
            "expires_at": 123456,
        },
    )

    response = client.get("/api/oauth/callback?authorization_code=auth-code")

    assert response.status_code == 302
    assert response.headers["Location"] == "http://localhost:5173/oauth/callback?status=success"
    assert received_codes == ["auth-code"]


def test_callback_error_redirects_to_frontend(client):
    response = client.get("/api/oauth/callback?error=denied")

    assert response.status_code == 302
    assert response.headers["Location"] == (
        "http://localhost:5173/oauth/callback?status=error&message=denied"
    )


def test_exchange_requires_code(client):
    response = client.post("/api/oauth/exchange", json={})

    assert response.status_code == 400
    assert response.get_json() == {"error": "Missing authorization code"}


def test_exchange_success_sets_session(client, monkeypatch):
    def fake_exchange(code):
        assert code == "abc"
        return {
            "user": {"uid": 1, "fullname": "知乎用户"},
            "expires_at": 123456,
        }

    monkeypatch.setattr("zhihu_backend.routes._complete_oauth_exchange", fake_exchange)

    response = client.post("/api/oauth/exchange", json={"code": "abc"})

    assert response.status_code == 200
    assert response.get_json() == {
        "authenticated": True,
        "user": {"uid": 1, "fullname": "知乎用户"},
        "expires_at": 123456,
    }


def test_exchange_accepts_authorization_code(client, monkeypatch):
    def fake_exchange(code):
        assert code == "auth-code"
        return {
            "user": {"uid": 1, "fullname": "知乎用户"},
            "expires_at": 123456,
        }

    monkeypatch.setattr("zhihu_backend.routes._complete_oauth_exchange", fake_exchange)

    response = client.post("/api/oauth/exchange", json={"authorization_code": "auth-code"})

    assert response.status_code == 200
    assert response.get_json()["authenticated"] is True


def test_logout_clears_session(client):
    with client.session_transaction() as flask_session:
        flask_session["oauth"] = {"user": {"uid": 1}, "expires_at": 123456}

    response = client.post("/api/oauth/logout")

    assert response.status_code == 200
    assert response.get_json() == {"ok": True}
    assert client.get("/api/oauth/me").status_code == 401


def login_test_user(client):
    client.post(
        "/api/auth/password-login",
        json={"email": "test@example.com", "password": "123456"},
    )


def login_other_user(client):
    client.post(
        "/api/auth/password-login",
        json={"email": "other@example.com", "password": "123456"},
    )


def write_generated_story(data_dir: Path, *, game_id: str = "game-1001", work_id: str = "1001") -> None:
    for name in ["games", "scenes", "states", "conversations"]:
        (data_dir / name).mkdir(parents=True, exist_ok=True)

    (data_dir / "games" / f"{game_id}.json").write_text(
        json.dumps(
            {
                "game_id": game_id,
                "work_id": work_id,
                "title": "整合故事",
                "author_name": "整合作者",
                "attribution": "改编自知乎盐言故事《整合故事》，作者：整合作者",
                "initial_scene_id": f"{game_id}_scene_start",
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (data_dir / "scenes" / f"{game_id}.json").write_text(
        json.dumps(
            [
                {
                    "scene_id": f"{game_id}_scene_start",
                    "content": "你站在门前。",
                    "is_ending": False,
                    "choices": [{"choice_id": "c1", "text": "推门", "next_scene_id": f"{game_id}_scene_1"}],
                },
                {
                    "scene_id": f"{game_id}_scene_1",
                    "content": "门开了。",
                    "is_ending": False,
                    "choices": [{"choice_id": "c2", "text": "走向结局", "next_scene_id": None}],
                },
                {
                    "scene_id": f"{game_id}_ending_1",
                    "content": "结局一。",
                    "is_ending": True,
                    "choices": [],
                },
                {
                    "scene_id": f"{game_id}_ending_2",
                    "content": "结局二。",
                    "is_ending": True,
                    "choices": [],
                },
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (data_dir / "states" / f"{game_id}.json").write_text(
        json.dumps(
            {
                "game_id": game_id,
                "current_scene_id": f"{game_id}_scene_start",
                "history_scenes": [f"{game_id}_scene_start"],
                "flags": {},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (data_dir / "conversations" / f"{game_id}.json").write_text(
        json.dumps([{"role": "system", "content": "共享记录不应被用户进度读取。"}], ensure_ascii=False),
        encoding="utf-8",
    )


def user_record_dir(data_dir: Path, user_key: str) -> Path:
    hashed = hashlib.sha256(user_key.encode("utf-8")).hexdigest()[:24]
    return data_dir / "user_records" / hashed


def test_stories_requires_auth(client):
    response = client.get("/api/stories")

    assert response.status_code == 401


def test_stories_returns_filtered_story_list_with_author(client, monkeypatch):
    class FakeResponse:
        def __init__(self, payload):
            self._payload = payload

        status_code = 200

        def json(self):
            return self._payload

    story_list = {
        "status": 0,
        "data": [
            {
                "work_id": "1001",
                "title": "故事一",
                "artwork": "https://example.com/art.jpg",
                "tab_artwork": "",
                "description": "简介",
                "labels": ["悬疑"],
            },
            {
                "work_id": "1002",
                "title": "故事二",
                "artwork": "",
                "tab_artwork": "",
                "description": "第二个简介",
                "labels": ["史脑洞"],
            },
            {
                "work_id": "1003",
                "title": "故事三",
                "artwork": "",
                "tab_artwork": "",
                "description": "不展示",
                "labels": ["都市"],
            },
        ],
    }
    story_details = {
        "1001": {
            "status": 0,
            "data": {
                "work_id": "1001",
                "author_name": "作者一",
                "author_avatar": "https://example.com/a1.jpg",
                "labels": ["悬疑"],
            },
        },
        "1002": {
            "status": 0,
            "data": {
                "work_id": "1002",
                "author_name": "作者二",
                "author_avatar": "https://example.com/a2.jpg",
                "labels": ["史脑洞"],
            },
        },
    }
    detail_calls = []

    def fake_get(url, headers, timeout, params=None):
        assert headers["X-App-Key"] == "community-key"
        assert timeout == 20
        if url == "https://openapi.zhihu.com/openapi/hackathon_story/list":
            return FakeResponse(story_list)

        assert url == "https://openapi.zhihu.com/openapi/hackathon_story/detail"
        work_id = params["work_id"]
        detail_calls.append(work_id)
        return FakeResponse(story_details[work_id])

    login_test_user(client)
    monkeypatch.setattr("zhihu_backend.chat_gateway.requests.get", fake_get)

    response = client.get("/api/stories")

    assert response.status_code == 200
    assert response.get_json()["stories"] == [
        {
            "work_id": "1001",
            "title": "故事一",
            "artwork": "https://example.com/art.jpg",
            "tab_artwork": "",
            "description": "简介",
            "labels": ["悬疑"],
            "author_name": "作者一",
            "author_avatar": "https://example.com/a1.jpg",
        },
        {
            "work_id": "1002",
            "title": "故事二",
            "artwork": "",
            "tab_artwork": "",
            "description": "第二个简介",
            "labels": ["史脑洞"],
            "author_name": "作者二",
            "author_avatar": "https://example.com/a2.jpg",
        },
    ]
    assert detail_calls == ["1001", "1002"]


def test_chat_message_routes_to_hot_list(app, client, monkeypatch):
    login_test_user(client)
    app.config["ZHIHU_SETTINGS"] = replace(
        app.config["ZHIHU_SETTINGS"],
        data_access_secret="data-secret",
    )

    class FakeDataApi:
        def __init__(self, access_secret):
            assert access_secret == "data-secret"

        def hot_list(self, limit=10):
            assert limit == 10
            return {
                "Total": 1,
                "Items": [
                    {
                        "Title": "热榜标题",
                        "Url": "https://www.zhihu.com/question/1",
                        "ThumbnailUrl": "",
                        "Summary": "摘要",
                    }
                ],
            }

    monkeypatch.setattr(
        "zhihu_backend.intent_agent._extract_plan",
        lambda settings, scene, message: {"tool": "hot_list", "params": {"limit": 10}},
    )
    monkeypatch.setattr("zhihu_backend.intent_agent.ZhihuDataApi", FakeDataApi)

    response = client.post(
        "/api/chat/message",
        json={"scene": "knowledge-castle", "message": "看看知乎热榜"},
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["scene"] == "knowledge-castle"
    assert body["intent"] == "hot_list"
    assert "热榜标题" in body["reply"]
    assert body["suggestions"]


def test_intent_agent_allows_search_from_friend_scene(settings, monkeypatch):
    settings = replace(
        settings,
        data_access_secret="data-secret",
        llm_api_key="sk-kimi-test",
        llm_api_base="https://api.kimi.com/coding/",
        llm_model="kimi-for-coding",
    )

    class FakeDataApi:
        def __init__(self, access_secret):
            assert access_secret == "data-secret"

        def zhihu_search(self, query, count=5):
            assert query == "AI Agent"
            assert count == 3
            return {
                "Items": [
                    {
                        "Title": "AI Agent 入门",
                        "AuthorName": "知乎作者",
                    }
                ]
            }

    class FakeLLMClient:
        calls = []

        def __init__(self, api_key, api_base, model, timeout=30):
            assert api_key == "sk-kimi-test"
            assert api_base == "https://api.kimi.com/coding/"
            assert model == "kimi-for-coding"

        def chat_completion(self, messages):
            self.calls.append(messages)
            if "意图识别器" in messages[0]["content"]:
                return {
                    "choices": [
                        {
                            "message": {
                                "content": '{"tool":"zhihu_search","params":{"query":"AI Agent","count":3}}'
                            }
                        }
                    ]
                }
            return {"choices": [{"message": {"content": "润色后的搜索结果：AI Agent 入门 - 知乎作者"}}]}

    monkeypatch.setattr("zhihu_backend.intent_agent.ZhihuDataApi", FakeDataApi)
    monkeypatch.setattr("zhihu_backend.intent_agent.IntentLLMClient", FakeLLMClient)

    result = run_intent_agent(settings, {}, "friend-castle", "帮我在知乎搜索 AI Agent")

    assert result["intent"] == "zhihu_search"
    assert result["reply"] == "润色后的搜索结果：AI Agent 入门 - 知乎作者"
    assert "AI Agent 入门" in result["raw_reply"]
    assert len(FakeLLMClient.calls) == 2


def test_data_api_non_json_response_becomes_gateway_error(monkeypatch):
    from zhihu_backend.chat_gateway import ChatGatewayError
    from zhihu_backend.intent_agent import ZhihuDataApi

    class FakeResponse:
        status_code = 200

        def json(self):
            raise ValueError("not json")

    monkeypatch.setattr("zhihu_backend.intent_agent.requests.post", lambda *args, **kwargs: FakeResponse())

    with pytest.raises(ChatGatewayError) as exc_info:
        ZhihuDataApi("data-secret").chat_completion("zhida-fast-1p5", [{"role": "user", "content": "hello"}])

    assert exc_info.value.status_code == 502
    assert exc_info.value.message == "Data API chat request failed"


def test_zhihu_answer_uses_configured_llm_without_data_secret(settings, monkeypatch):
    settings = replace(
        settings,
        data_access_secret="",
        llm_api_key="sk-kimi-test",
        llm_api_base="https://api.kimi.com/coding/",
        llm_model="kimi-for-coding",
    )

    class FakeLLMClient:
        calls = []

        def __init__(self, api_key, api_base, model, timeout=30):
            pass

        def chat_completion(self, messages):
            self.calls.append(messages)
            if "意图识别器" in messages[0]["content"]:
                return {
                    "choices": [
                        {"message": {"content": '{"tool":"zhihu_answer","params":{"question":"怎么做测试"}}'}}
                    ]
                }
            return {"choices": [{"message": {"content": "可以先写一个最小测试用例。"}}]}

    monkeypatch.setattr("zhihu_backend.intent_agent.IntentLLMClient", FakeLLMClient)

    result = run_intent_agent(settings, {}, "knowledge-castle", "怎么做测试")

    assert result["intent"] == "zhihu_answer"
    assert result["reply"] == "可以先写一个最小测试用例。"
    assert len(FakeLLMClient.calls) == 3


def test_extract_plan_uses_configured_llm(settings, monkeypatch):
    settings = replace(
        settings,
        llm_api_key="sk-kimi-test",
        llm_api_base="https://api.kimi.com/coding/",
        llm_model="kimi-for-coding",
    )

    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "choices": [
                    {
                        "message": {
                            "content": '{"tool":"zhihu_search","params":{"query":"AI Agent","count":3}}'
                        }
                    }
                ]
            }

    def fake_post(url, headers, json, timeout):
        assert url == "https://api.kimi.com/coding/chat/completions"
        assert headers["Authorization"] == "Bearer sk-kimi-test"
        assert headers["Content-Type"] == "application/json"
        assert json["model"] == "kimi-for-coding"
        assert json["stream"] is False
        assert json["messages"][0]["role"] == "system"
        assert "allowed_tools" in json["messages"][1]["content"]
        assert timeout == 20
        return FakeResponse()

    monkeypatch.setattr("zhihu_backend.intent_agent.requests.post", fake_post)

    plan = _extract_plan_with_llm(settings, "knowledge-castle", "在知乎搜索 AI Agent")

    assert plan == {"tool": "zhihu_search", "params": {"query": "AI Agent", "count": 3}}


def test_intent_llm_client_supports_kimi_messages_api(monkeypatch):
    class FakeResponse:
        status_code = 200

        def json(self):
            return {"content": [{"type": "text", "text": "Kimi reply"}]}

    def fake_post(url, headers, json, timeout):
        assert url == "https://api.kimi.com/coding/v1/messages"
        assert headers["x-api-key"] == "sk-kimi-test"
        assert headers["anthropic-version"] == "2023-06-01"
        assert "Authorization" not in headers
        assert json["model"] == "kimi-for-coding"
        assert json["max_tokens"] == 40960
        assert json["system"] == "system prompt"
        assert json["messages"] == [{"role": "user", "content": "hello"}]
        assert timeout == 20
        return FakeResponse()

    monkeypatch.setattr("zhihu_backend.intent_agent.requests.post", fake_post)

    result = IntentLLMClient(
        "sk-kimi-test",
        "https://api.kimi.com/coding/v1",
        "kimi-for-coding",
        timeout=20,
    ).chat_completion(
        [
            {"role": "system", "content": "system prompt"},
            {"role": "user", "content": "hello"},
        ]
    )

    assert result == {"choices": [{"message": {"content": "Kimi reply"}}]}


def test_chat_completions_url_accepts_full_endpoint():
    assert (
        _chat_completions_url("https://api.example.com/v1/chat/completions")
        == "https://api.example.com/v1/chat/completions"
    )


def test_chat_message_rejects_invalid_scene(client):
    login_test_user(client)

    response = client.post("/api/chat/message", json={"scene": "bad", "message": "hello"})

    assert response.status_code == 400
    assert response.get_json()["error"] == "Unsupported chat scene"


def test_story_start_loads_generated_game(client, monkeypatch):
    class FakeStoryGameService:
        def __init__(self, settings):
            assert settings.story_game_data_dir

        def start_user_game(self, work_id, user_key):
            assert work_id == "1001"
            assert user_key == "password:test@example.com"
            return {
                "game_id": "game-1",
                "attribution": "改编自故事",
                "current_scene": {
                    "scene_id": "start",
                    "content": "你醒来了。",
                    "choices": [{"choice_id": "c1", "text": "出门"}],
                },
            }

        def get_user_conversations(self, game_id, user_key):
            assert game_id == "game-1"
            assert user_key == "password:test@example.com"
            return {"messages": [{"role": "system", "content": "你醒来了。"}]}

        def create_game(self, work_id):
            raise AssertionError("story start must not initialize games")

    login_test_user(client)
    monkeypatch.setattr("zhihu_backend.routes.StoryGameService", FakeStoryGameService)

    response = client.post("/api/chat/story/start", json={"work_id": "1001"})

    assert response.status_code == 200
    body = response.get_json()
    assert body["game_id"] == "game-1"
    assert body["messages"] == [
        {"role": "assistant", "content": "改编自故事"},
        {"role": "assistant", "content": "你醒来了。"},
    ]
    assert body["choices"] == [{"choice_id": "c1", "text": "出门"}]


def test_story_start_reuses_existing_game(client, monkeypatch):
    class FakeStoryGameService:
        def __init__(self, settings):
            pass

        def get_user_game(self, game_id, user_key):
            assert game_id == "game-1"
            assert user_key == "password:test@example.com"
            return {
                "game_id": "game-1",
                "attribution": "改编自故事",
                "current_scene": {
                    "scene_id": "start",
                    "content": "旧场景",
                    "choices": [{"choice_id": "c1", "text": "继续"}],
                },
            }

        def get_user_conversations(self, game_id, user_key):
            assert user_key == "password:test@example.com"
            return {"messages": [{"role": "system", "content": "旧场景"}]}

    login_test_user(client)
    with client.session_transaction() as flask_session:
        flask_session["story_games"] = {"1001": "game-1"}
    monkeypatch.setattr("zhihu_backend.routes.StoryGameService", FakeStoryGameService)

    response = client.post("/api/chat/story/start", json={"work_id": "1001"})

    assert response.status_code == 200
    body = response.get_json()
    assert body["game_id"] == "game-1"
    assert body["messages"] == [
        {"role": "assistant", "content": "改编自故事"},
        {"role": "assistant", "content": "旧场景"},
    ]


def test_story_start_recreates_missing_session_game(client, monkeypatch):
    class FakeStoryGameService:
        def __init__(self, settings):
            pass

        def get_user_game(self, game_id, user_key):
            assert game_id == "missing-game"
            assert user_key == "password:test@example.com"
            raise ChatGatewayError("Game not found", status_code=404)

        def start_user_game(self, work_id, user_key):
            assert work_id == "1001"
            assert user_key == "password:test@example.com"
            return {
                "game_id": "new-game",
                "attribution": "改编自故事",
                "current_scene": {
                    "scene_id": "start",
                    "content": "新场景",
                    "choices": [],
                },
            }

        def get_user_conversations(self, game_id, user_key):
            assert game_id == "new-game"
            assert user_key == "password:test@example.com"
            return {"messages": [{"role": "system", "content": "新场景"}]}

        def create_game(self, work_id):
            raise AssertionError("story start must not initialize games")

    login_test_user(client)
    with client.session_transaction() as flask_session:
        flask_session["story_games"] = {"1001": "missing-game"}
    monkeypatch.setattr("zhihu_backend.routes.StoryGameService", FakeStoryGameService)

    response = client.post("/api/chat/story/start", json={"work_id": "1001"})

    assert response.status_code == 200
    body = response.get_json()
    assert body["game_id"] == "new-game"
    assert body["messages"] == [
        {"role": "assistant", "content": "改编自故事"},
        {"role": "assistant", "content": "新场景"},
    ]


def test_story_start_reports_missing_generated_game(client, monkeypatch):
    class FakeStoryGameService:
        def __init__(self, settings):
            pass

        def start_user_game(self, work_id, user_key):
            assert work_id == "1001"
            assert user_key == "password:test@example.com"
            raise ChatGatewayError("Story game has not been generated", status_code=404)

        def create_game(self, work_id):
            raise AssertionError("story start must not initialize games")

    login_test_user(client)
    monkeypatch.setattr("zhihu_backend.routes.StoryGameService", FakeStoryGameService)

    response = client.post("/api/chat/story/start", json={"work_id": "1001"})

    assert response.status_code == 404
    assert response.get_json() == {
        "authenticated": True,
        "error": "Story game has not been generated",
    }


def test_story_interact_forwards_to_story_game(client, monkeypatch):
    class FakeStoryGameService:
        def __init__(self, settings):
            pass

        def interact(self, game_id, *, user_key=None, user_input=None, choice_id=None):
            assert game_id == "game-1"
            assert user_key == "password:test@example.com"
            assert choice_id == "c1"
            return {
                "narrative": "你走出门。",
                "choices": [{"choice_id": "c2", "text": "继续"}],
                "is_ending": False,
            }

    login_test_user(client)
    monkeypatch.setattr("zhihu_backend.routes.StoryGameService", FakeStoryGameService)

    response = client.post(
        "/api/chat/story/interact",
        json={"game_id": "game-1", "choice_id": "c1"},
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["messages"] == [{"role": "assistant", "content": "你走出门。"}]
    assert body["choices"] == [{"choice_id": "c2", "text": "继续"}]


def test_story_start_uses_integrated_story_service(app, client, monkeypatch):
    data_dir = Path(app.config["ZHIHU_SETTINGS"].story_game_data_dir)
    write_generated_story(data_dir)

    def fail_llm(*args, **kwargs):
        raise AssertionError("story start must not call LLM")

    monkeypatch.setattr("zhihu_backend.story_game_service.IntentLLMClient", fail_llm)

    login_test_user(client)
    response = client.post("/api/chat/story/start", json={"work_id": "1001"})

    assert response.status_code == 200
    body = response.get_json()
    assert body["game_id"]
    assert body["attribution"] == "改编自知乎盐言故事《整合故事》，作者：整合作者"
    assert body["messages"] == [
        {"role": "assistant", "content": "改编自知乎盐言故事《整合故事》，作者：整合作者"},
        {"role": "assistant", "content": "你站在门前。"},
    ]

    interact_response = client.post(
        "/api/chat/story/interact",
        json={"game_id": "game-1001", "choice_id": "c1"},
    )

    assert interact_response.status_code == 200
    interact_body = interact_response.get_json()
    assert interact_body["messages"] == [{"role": "assistant", "content": "门开了。"}]
    assert interact_body["choices"] == [{"choice_id": "c2", "next_scene_id": None, "text": "走向结局"}]

    ending_response = client.post(
        "/api/chat/story/interact",
        json={"game_id": "game-1001", "choice_id": "c2"},
    )

    assert ending_response.status_code == 200
    ending_body = ending_response.get_json()
    assert ending_body["is_ending"] is True
    assert ending_body["messages"][0]["content"] in {"结局一。", "结局二。"}
    assert ending_body["choices"] == []


def test_story_user_records_are_independent_and_restart_current_user_only(app, client):
    data_dir = Path(app.config["ZHIHU_SETTINGS"].story_game_data_dir)
    write_generated_story(data_dir)

    login_test_user(client)
    start_response = client.post("/api/chat/story/start", json={"work_id": "1001"})
    assert start_response.status_code == 200
    interact_response = client.post(
        "/api/chat/story/interact",
        json={"game_id": "game-1001", "choice_id": "c1"},
    )
    assert interact_response.status_code == 200

    restart_response = client.post(
        "/api/chat/story/restart",
        json={"game_id": "game-1001", "work_id": "1001"},
    )
    assert restart_response.status_code == 200
    restarted = restart_response.get_json()
    assert restarted["messages"] == [
        {"role": "assistant", "content": "改编自知乎盐言故事《整合故事》，作者：整合作者"},
        {"role": "assistant", "content": "你站在门前。"},
    ]
    assert restarted["choices"] == [{"choice_id": "c1", "next_scene_id": "game-1001_scene_1", "text": "推门"}]

    login_other_user(client)
    other_start = client.post("/api/chat/story/start", json={"work_id": "1001"})
    assert other_start.status_code == 200
    other_interact = client.post(
        "/api/chat/story/interact",
        json={"game_id": "game-1001", "choice_id": "c1"},
    )
    assert other_interact.status_code == 200

    login_test_user(client)
    first_user_start = client.post("/api/chat/story/start", json={"work_id": "1001"})
    assert first_user_start.status_code == 200
    assert first_user_start.get_json()["messages"] == restarted["messages"]

    login_other_user(client)
    second_user_start = client.post("/api/chat/story/start", json={"work_id": "1001"})
    assert second_user_start.status_code == 200
    second_messages = second_user_start.get_json()["messages"]
    assert {"role": "assistant", "content": "门开了。"} in second_messages


def test_story_interact_rejects_missing_generated_scene(app, client):
    data_dir = Path(app.config["ZHIHU_SETTINGS"].story_game_data_dir)
    for name in ["games", "scenes", "states", "conversations"]:
        (data_dir / name).mkdir(parents=True, exist_ok=True)

    (data_dir / "games" / "game-missing-scene.json").write_text(
        json.dumps(
            {
                "game_id": "game-missing-scene",
                "work_id": "1002",
                "title": "缺失分支",
                "attribution": "改编自故事",
                "initial_scene_id": "game-missing-scene_start",
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (data_dir / "scenes" / "game-missing-scene.json").write_text(
        json.dumps(
            [
                {
                    "scene_id": "game-missing-scene_start",
                    "content": "开场",
                    "is_ending": False,
                    "choices": [
                        {
                            "choice_id": "c1",
                            "text": "进入缺失分支",
                            "next_scene_id": "game-missing-scene_next",
                        }
                    ],
                }
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (data_dir / "states" / "game-missing-scene.json").write_text(
        json.dumps(
            {
                "game_id": "game-missing-scene",
                "current_scene_id": "game-missing-scene_start",
                "history_scenes": ["game-missing-scene_start"],
                "flags": {},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (data_dir / "conversations" / "game-missing-scene.json").write_text("[]", encoding="utf-8")

    login_test_user(client)
    start_response = client.post("/api/chat/story/start", json={"work_id": "1002"})
    assert start_response.status_code == 200
    response = client.post(
        "/api/chat/story/interact",
        json={"game_id": "game-missing-scene", "choice_id": "c1"},
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["narrative"].startswith("当前分支已损坏，已回到起点。")
    assert body["choices"] == [{"choice_id": "c1", "text": "进入缺失分支", "next_scene_id": "game-missing-scene_next"}]


def test_story_interact_recovers_from_missing_current_scene(app, client):
    data_dir = Path(app.config["ZHIHU_SETTINGS"].story_game_data_dir)
    write_generated_story(data_dir)

    login_test_user(client)
    client.post("/api/chat/story/start", json={"work_id": "1001"})

    record_dir = user_record_dir(data_dir, "password:test@example.com")
    (record_dir / "states").mkdir(parents=True, exist_ok=True)
    (record_dir / "conversations").mkdir(parents=True, exist_ok=True)
    (record_dir / "states" / "game-1001.json").write_text(
        json.dumps(
            {
                "game_id": "game-1001",
                "current_scene_id": "missing-scene",
                "history_scenes": ["game-1001_scene_start", "missing-scene"],
                "flags": {},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    response = client.post(
        "/api/chat/story/interact",
        json={"game_id": "game-1001", "choice_id": "c1"},
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["narrative"].startswith("剧情节点已损坏，已回到起点。")
    assert body["choices"] == [{"choice_id": "c1", "next_scene_id": "game-1001_scene_1", "text": "推门"}]


def test_story_interact_recovers_from_missing_branch_without_endings(app, client):
    data_dir = Path(app.config["ZHIHU_SETTINGS"].story_game_data_dir)
    for name in ["games", "scenes", "states", "conversations"]:
        (data_dir / name).mkdir(parents=True, exist_ok=True)

    (data_dir / "games" / "game-broken.json").write_text(
        json.dumps(
            {
                "game_id": "game-broken",
                "work_id": "1003",
                "title": "断裂分支",
                "attribution": "改编自故事",
                "initial_scene_id": "game-broken_start",
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (data_dir / "scenes" / "game-broken.json").write_text(
        json.dumps(
            [
                {
                    "scene_id": "game-broken_start",
                    "content": "开场",
                    "is_ending": False,
                    "choices": [
                        {"choice_id": "c1", "text": "走向坏分支", "next_scene_id": "missing-branch"}
                    ],
                }
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    login_test_user(client)
    client.post("/api/chat/story/start", json={"work_id": "1003"})

    response = client.post(
        "/api/chat/story/interact",
        json={"game_id": "game-broken", "choice_id": "c1"},
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["narrative"].startswith("当前分支已损坏，已回到起点。")
    assert body["choices"] == [{"choice_id": "c1", "text": "走向坏分支", "next_scene_id": "missing-branch"}]
