import pytest

from zhihu_backend import create_app
from zhihu_backend.config import Settings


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
