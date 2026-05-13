import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _bool_env(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    secret_key: str
    zhihu_app_id: str
    zhihu_app_key: str
    zhihu_redirect_uri: str
    frontend_base_url: str
    cors_origins: list[str]
    zhihu_authorize_url: str = "https://openapi.zhihu.com/authorize"
    zhihu_access_token_url: str = "https://openapi.zhihu.com/access_token"
    zhihu_user_url: str = "https://openapi.zhihu.com/user"
    password_users_file: str = ""
    community_app_key: str = ""
    community_app_secret: str = ""
    data_access_secret: str = ""
    llm_api_key: str = ""
    llm_api_base: str = ""
    llm_model: str = "kimi-for-coding"
    intent_llm_model: str = "zhida-fast-1p5"
    story_game_data_dir: str = ""
    chat_mock_mode: bool = False
    session_cookie_secure: bool = False
    session_cookie_samesite: str = "Lax"

    @classmethod
    def from_env(cls) -> "Settings":
        env_path = Path(__file__).resolve().parents[2] / ".env"
        load_dotenv(env_path)

        frontend_base_url = os.getenv("FRONTEND_BASE_URL", "http://localhost:5173")

        default_users_file = str(env_path.parent / "auth_users.txt")
        default_story_game_data_dir = str(env_path.parent / "data" / "story_games")

        zhihu_app_id = os.getenv("ZHIHU_APP_ID", os.getenv("app_key", ""))
        zhihu_app_key = os.getenv("ZHIHU_APP_KEY", os.getenv("app_secret", ""))

        return cls(
            secret_key=os.getenv("SECRET_KEY", "dev-only-change-me"),
            zhihu_app_id=zhihu_app_id,
            zhihu_app_key=zhihu_app_key,
            zhihu_redirect_uri=os.getenv(
                "ZHIHU_REDIRECT_URI",
                "http://localhost:5050/api/oauth/callback",
            ),
            frontend_base_url=frontend_base_url.rstrip("/"),
            cors_origins=_split_csv(os.getenv("CORS_ORIGINS", frontend_base_url)),
            zhihu_authorize_url=os.getenv(
                "ZHIHU_AUTHORIZE_URL",
                "https://openapi.zhihu.com/authorize",
            ),
            zhihu_access_token_url=os.getenv(
                "ZHIHU_ACCESS_TOKEN_URL",
                "https://openapi.zhihu.com/access_token",
            ),
            zhihu_user_url=os.getenv("ZHIHU_USER_URL", "https://openapi.zhihu.com/user"),
            password_users_file=os.getenv("PASSWORD_USERS_FILE", default_users_file),
            community_app_key=os.getenv("COMMUNITY_APP_KEY", os.getenv("app_key", zhihu_app_id)),
            community_app_secret=os.getenv(
                "COMMUNITY_APP_SECRET",
                os.getenv("app_secret", zhihu_app_key),
            ),
            data_access_secret=os.getenv(
                "ZHIHU_DATA_ACCESS_SECRET",
                os.getenv(
                    "ZHIHU_BEARER_TOKEN",
                    os.getenv("ZHIHU_BEAR_TOKEN", os.getenv("zhihu_bear_token", "")),
                ),
            ),
            llm_api_key=os.getenv("LLM_API_KEY", ""),
            llm_api_base=os.getenv("LLM_API_BASE", "").rstrip("/"),
            llm_model=os.getenv("LLM_MODEL", "kimi-for-coding"),
            intent_llm_model=os.getenv("INTENT_LLM_MODEL", "zhida-fast-1p5"),
            story_game_data_dir=os.getenv("STORY_GAME_DATA_DIR", default_story_game_data_dir),
            chat_mock_mode=_bool_env(os.getenv("CHAT_MOCK_MODE"), False),
            session_cookie_secure=_bool_env(os.getenv("SESSION_COOKIE_SECURE"), False),
            session_cookie_samesite=os.getenv("SESSION_COOKIE_SAMESITE", "Lax"),
        )

    def to_flask_config(self) -> dict[str, object]:
        return {
            "SECRET_KEY": self.secret_key,
            "SESSION_COOKIE_HTTPONLY": True,
            "SESSION_COOKIE_SECURE": self.session_cookie_secure,
            "SESSION_COOKIE_SAMESITE": self.session_cookie_samesite,
            "ZHIHU_SETTINGS": self,
        }
