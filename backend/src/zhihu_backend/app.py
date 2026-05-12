from flask import Flask
from flask_cors import CORS

from .config import Settings
from .routes import api


def create_app(settings: Settings | None = None) -> Flask:
    app_settings = settings or Settings.from_env()

    app = Flask(__name__)
    app.config.update(app_settings.to_flask_config())

    CORS(
        app,
        origins=app_settings.cors_origins,
        supports_credentials=True,
    )

    app.register_blueprint(api)

    return app
