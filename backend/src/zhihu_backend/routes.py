from __future__ import annotations

import time
from urllib.parse import urlencode

from flask import Blueprint, current_app, jsonify, redirect, request, session

from .config import Settings
from .chat_gateway import (
    ChatGatewayError,
    get_story_list,
    mock_chat_reply,
    normalize_story_game,
    normalize_story_interaction,
    normalize_story_start,
    require_authenticated,
)
from .intent_agent import run_intent_agent
from .oauth_client import OAuthError, ZhihuOAuthClient
from .password_auth import PasswordAuthError, verify_password_user
from .story_game_service import StoryGameService

api = Blueprint("api", __name__)


def _settings() -> Settings:
    return current_app.config["ZHIHU_SETTINGS"]


def _oauth_client(settings: Settings) -> ZhihuOAuthClient:
    return ZhihuOAuthClient(
        access_token_url=settings.zhihu_access_token_url,
        user_url=settings.zhihu_user_url,
    )


def _frontend_callback_url(status: str, message: str | None = None) -> str:
    settings = _settings()
    params = {"status": status}
    if message:
        params["message"] = message
    return f"{settings.frontend_base_url}/oauth/callback?{urlencode(params)}"


def _store_oauth_session(access_token: str, token_type: str, expires_in: int, user: dict) -> dict:
    expires_at = int(time.time()) + int(expires_in)
    session["oauth"] = {
        "access_token": access_token,
        "token_type": token_type,
        "expires_at": expires_at,
        "user": user,
    }
    session.permanent = False
    return session["oauth"]


def _store_password_session(user: dict) -> dict:
    session["password_auth"] = {
        "user": user,
    }
    session.permanent = False
    return session["password_auth"]


def _story_user_key() -> str:
    password_state = session.get("password_auth") or {}
    password_user = password_state.get("user") or {}
    email = str(password_user.get("email") or "").strip().lower()
    if email:
        return f"password:{email}"

    oauth_state = session.get("oauth") or {}
    oauth_user = oauth_state.get("user") or {}
    uid = oauth_user.get("uid") or oauth_user.get("id") or oauth_user.get("url_token")
    if uid:
        return f"zhihu:{uid}"

    raise ChatGatewayError("Authentication required", status_code=401)


def _complete_oauth_exchange(code: str) -> dict:
    settings = _settings()
    if not settings.zhihu_app_id or not settings.zhihu_app_key:
        raise OAuthError("Missing Zhihu OAuth app credentials", status_code=500)

    client = _oauth_client(settings)
    token = client.exchange_code(
        app_id=settings.zhihu_app_id,
        app_key=settings.zhihu_app_key,
        redirect_uri=settings.zhihu_redirect_uri,
        code=code,
    )
    user = client.get_user_info(token.access_token)
    return _store_oauth_session(
        access_token=token.access_token,
        token_type=token.token_type,
        expires_in=token.expires_in,
        user=user,
    )


@api.get("/health")
def health():
    return jsonify({"ok": True})


@api.get("/api/oauth/authorize")
def oauth_authorize():
    settings = _settings()
    if not settings.zhihu_app_id:
        return jsonify({"error": "Missing Zhihu OAuth app id"}), 500

    query = urlencode(
        {
            "redirect_uri": settings.zhihu_redirect_uri,
            "app_id": settings.zhihu_app_id,
            "response_type": "code",
        }
    )
    return redirect(f"{settings.zhihu_authorize_url}?{query}", code=302)


@api.get("/api/oauth/callback")
def oauth_callback():
    error = request.args.get("error")
    code = request.args.get("code") or request.args.get("authorization_code")

    if error:
        return redirect(_frontend_callback_url("error", error), code=302)

    if not code:
        return redirect(_frontend_callback_url("error", "Missing authorization code"), code=302)

    try:
        _complete_oauth_exchange(code)
    except OAuthError as exc:
        return redirect(_frontend_callback_url("error", exc.message), code=302)

    return redirect(_frontend_callback_url("success"), code=302)


@api.post("/api/oauth/exchange")
def oauth_exchange():
    payload = request.get_json(silent=True) or {}
    code = payload.get("code") or payload.get("authorization_code")
    if not code:
        return jsonify({"error": "Missing authorization code"}), 400

    try:
        oauth_state = _complete_oauth_exchange(str(code))
    except OAuthError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    return jsonify(
        {
            "authenticated": True,
            "user": oauth_state["user"],
            "expires_at": oauth_state["expires_at"],
        }
    )


@api.post("/api/auth/password-login")
def password_login():
    payload = request.get_json(silent=True) or {}
    email = str(payload.get("email") or "").strip()
    password = str(payload.get("password") or "")

    if not email or not password:
        return jsonify({"error": "Please enter email and password"}), 400

    settings = _settings()
    try:
        user = verify_password_user(settings.password_users_file, email, password)
    except PasswordAuthError as exc:
        return jsonify({"error": str(exc)}), 503

    if not user:
        return jsonify({"error": "Email login failed. Please use Zhihu login."}), 401

    auth_state = _store_password_session(user)
    return jsonify(
        {
            "authenticated": True,
            "user": auth_state["user"],
        }
    )


@api.get("/api/stories")
def stories():
    try:
        require_authenticated(session)
        story_items = get_story_list(_settings())
    except ChatGatewayError as exc:
        return jsonify({"error": exc.message, "authenticated": False}), exc.status_code

    return jsonify({"stories": story_items})


@api.post("/api/chat/message")
def chat_message():
    payload = request.get_json(silent=True) or {}
    scene = str(payload.get("scene") or "")
    message = str(payload.get("message") or "")

    try:
        require_authenticated(session)
        settings = _settings()
        if settings.chat_mock_mode:
            result = mock_chat_reply(scene, message)
        else:
            result = run_intent_agent(settings, session, scene, message)
    except ChatGatewayError as exc:
        return jsonify({"error": exc.message, "authenticated": exc.status_code != 401}), exc.status_code

    return jsonify(result)


@api.post("/api/chat/story/start")
def chat_story_start():
    payload = request.get_json(silent=True) or {}
    work_id = str(payload.get("work_id") or "").strip()
    if not work_id:
        return jsonify({"error": "work_id is required"}), 400

    try:
        require_authenticated(session)
        settings = _settings()
        story_games = session.setdefault("story_games", {})
        user_key = _story_user_key()
        game_id = story_games.get(work_id)
        service = StoryGameService(settings)

        if game_id:
            try:
                info = service.get_user_game(game_id, user_key)
                conversations = service.get_user_conversations(game_id, user_key)
                result = normalize_story_game(info, conversations, work_id)
            except ChatGatewayError as exc:
                if exc.status_code != 404:
                    raise
                story_games.pop(work_id, None)
                game_id = None

        if not game_id:
            info = service.start_user_game(work_id, user_key)
            conversations = service.get_user_conversations(info["game_id"], user_key)
            game_id = info.get("game_id")
            if game_id:
                story_games[work_id] = game_id
                session["story_games"] = story_games
            result = normalize_story_game(info, conversations, work_id)
    except ChatGatewayError as exc:
        return jsonify({"error": exc.message, "authenticated": exc.status_code != 401}), exc.status_code

    return jsonify(result)


@api.post("/api/chat/story/restart")
def chat_story_restart():
    payload = request.get_json(silent=True) or {}
    game_id = str(payload.get("game_id") or "").strip()
    work_id = str(payload.get("work_id") or "").strip()
    if not game_id:
        return jsonify({"error": "game_id is required"}), 400

    try:
        require_authenticated(session)
        user_key = _story_user_key()
        service = StoryGameService(_settings())
        info = service.reset_user_game(game_id, user_key)
        conversations = service.get_user_conversations(game_id, user_key)
        result = normalize_story_game(info, conversations, work_id or str(info.get("metadata", {}).get("work_id", "")))
    except ChatGatewayError as exc:
        return jsonify({"error": exc.message, "authenticated": exc.status_code != 401}), exc.status_code

    return jsonify(result)


@api.post("/api/chat/story/interact")
def chat_story_interact():
    payload = request.get_json(silent=True) or {}
    game_id = str(payload.get("game_id") or "").strip()
    user_input = str(payload.get("input") or "").strip()
    choice_id = str(payload.get("choice_id") or "").strip()

    if not game_id:
        return jsonify({"error": "game_id is required"}), 400
    if not user_input and not choice_id:
        return jsonify({"error": "input or choice_id is required"}), 400

    try:
        require_authenticated(session)
        user_key = _story_user_key()
        service = StoryGameService(_settings())
        interaction = service.interact(
            game_id,
            user_key=user_key,
            user_input=user_input or None,
            choice_id=choice_id or None,
        )
        result = normalize_story_interaction(game_id, interaction)
    except ChatGatewayError as exc:
        return jsonify({"error": exc.message, "authenticated": exc.status_code != 401}), exc.status_code

    return jsonify(result)


@api.get("/api/oauth/me")
def oauth_me():
    oauth_state = session.get("oauth")
    password_state = session.get("password_auth")

    if not oauth_state and not password_state:
        return jsonify({"authenticated": False}), 401

    if password_state:
        return jsonify(
            {
                "authenticated": True,
                "provider": "password",
                "user": password_state["user"],
            }
        )

    return jsonify(
        {
            "authenticated": True,
            "provider": "zhihu",
            "user": oauth_state["user"],
            "expires_at": oauth_state["expires_at"],
        }
    )


@api.post("/api/oauth/logout")
def oauth_logout():
    session.pop("oauth", None)
    session.pop("password_auth", None)
    return jsonify({"ok": True})
