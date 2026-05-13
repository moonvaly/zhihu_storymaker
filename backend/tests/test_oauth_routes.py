from dataclasses import replace

import pytest

from zhihu_backend import create_app
from zhihu_backend.config import Settings
from zhihu_backend.intent_agent import (
    _chat_completions_url,
    _extract_plan_with_llm,
    run_intent_agent,
)


@pytest.fixture()
def settings(tmp_path):
    users_file = tmp_path / "auth_users.txt"
    users_file.write_text("test@example.com:123456:诗意的旅人\n", encoding="utf-8")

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
        story_game_base_url="http://story-game.test",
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


def test_story_start_creates_game(client, monkeypatch):
    class FakeStoryGameClient:
        def __init__(self, base_url):
            assert base_url == "http://story-game.test"

        def create_game(self, work_id):
            assert work_id == "1001"
            return {
                "game_id": "game-1",
                "attribution": "改编自故事",
                "initial_scene": {
                    "scene_id": "start",
                    "content": "你醒来了。",
                    "choices": [{"choice_id": "c1", "text": "出门"}],
                },
            }

    login_test_user(client)
    monkeypatch.setattr("zhihu_backend.routes.StoryGameClient", FakeStoryGameClient)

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
    class FakeStoryGameClient:
        def __init__(self, base_url):
            pass

        def get_game(self, game_id):
            assert game_id == "game-1"
            return {
                "game_id": "game-1",
                "attribution": "改编自故事",
                "current_scene": {
                    "scene_id": "start",
                    "content": "旧场景",
                    "choices": [{"choice_id": "c1", "text": "继续"}],
                },
            }

        def get_conversations(self, game_id):
            return {"messages": [{"role": "system", "content": "旧场景"}]}

    login_test_user(client)
    with client.session_transaction() as flask_session:
        flask_session["story_games"] = {"1001": "game-1"}
    monkeypatch.setattr("zhihu_backend.routes.StoryGameClient", FakeStoryGameClient)

    response = client.post("/api/chat/story/start", json={"work_id": "1001"})

    assert response.status_code == 200
    body = response.get_json()
    assert body["game_id"] == "game-1"
    assert body["messages"] == [
        {"role": "assistant", "content": "改编自故事"},
        {"role": "assistant", "content": "旧场景"},
    ]


def test_story_interact_forwards_to_story_game(client, monkeypatch):
    class FakeStoryGameClient:
        def __init__(self, base_url):
            pass

        def interact(self, game_id, *, user_input=None, choice_id=None):
            assert game_id == "game-1"
            assert choice_id == "c1"
            return {
                "narrative": "你走出门。",
                "choices": [{"choice_id": "c2", "text": "继续"}],
                "is_ending": False,
            }

    login_test_user(client)
    monkeypatch.setattr("zhihu_backend.routes.StoryGameClient", FakeStoryGameClient)

    response = client.post(
        "/api/chat/story/interact",
        json={"game_id": "game-1", "choice_id": "c1"},
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["messages"] == [{"role": "assistant", "content": "你走出门。"}]
    assert body["choices"] == [{"choice_id": "c2", "text": "继续"}]
