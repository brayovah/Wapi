import os

from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager

from .api.v1 import version_one as v1

load_dotenv()

UPLOAD_FOLDER = "app/static/img"


def _env_flag(name, default="0"):
    return os.getenv(name, default).lower() in ("1", "true", "yes")


def create_app():
    debug = _env_flag("FLASK_DEBUG")

    secret_key = os.getenv("SECRET_KEY")
    if not secret_key:
        if debug:
            secret_key = "dev-only-change-in-production"
        else:
            raise RuntimeError(
                "SECRET_KEY environment variable is required when FLASK_DEBUG is disabled"
            )

    app = Flask(__name__)
    app.config["DEBUG"] = debug
    CORS(app)

    app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
    app.config["SECRET_KEY"] = secret_key
    app.config["JWT_TOKEN_LOCATION"] = ["cookies"]
    app.config["JWT_ACCESS_COOKIE_PATH"] = "/"
    app.config["JWT_COOKIE_CSRF_PROTECT"] = False
    app.config["JWT_COOKIE_SECURE"] = not debug

    app.register_blueprint(v1)
    JWTManager(app)

    return app
