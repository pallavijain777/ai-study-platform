from pathlib import Path

import truststore

truststore.inject_into_ssl()  # trust the operating system's certificates (antivirus and company proxies)

from flask import Flask, jsonify, send_from_directory
from flask_bcrypt import Bcrypt
from flask_mail import Mail
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

db = SQLAlchemy()
bcrypt = Bcrypt()
mail = Mail()

UI_DIR = Path(__file__).resolve().parent.parent / "agent-learn-ui" / "dist"


def create_app(overrides: dict | None = None):
    app = Flask(__name__, static_folder=None)
    app.config.from_object("agent_learn_api.config.Config")
    app.config.update(overrides or {})
    if app.config["TRUST_PROXY"]:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

    db.init_app(app)
    bcrypt.init_app(app)
    mail.init_app(app)

    from agent_learn_api import models  # noqa: F401  (registers the tables)
    from agent_learn_api.routes import blueprints
    from agent_learn_api.utils.ai import AIUnavailable

    for bp in blueprints:
        app.register_blueprint(bp, url_prefix=f"/api{bp.url_prefix or ''}")

    with app.app_context():
        if db.engine.dialect.name == "sqlite":

            @event.listens_for(db.engine, "connect")
            def _wal(conn, _):
                conn.execute("PRAGMA journal_mode=WAL")

        db.create_all()

    @app.errorhandler(AIUnavailable)
    def ai_unavailable(e):
        return jsonify(error=str(e), code=e.code), 503

    @app.errorhandler(HTTPException)
    def http_error(e):
        message = "That file is too large. The limit is 10 MB." if e.code == 413 else e.description
        return jsonify(error=message), e.code

    @app.errorhandler(Exception)
    def server_error(e):
        app.logger.exception("Unhandled error")
        return jsonify(error="Something went wrong on the server. Please try again."), 500

    # In production the same server also delivers the built website.
    @app.get("/", defaults={"path": ""})
    @app.get("/<path:path>")
    def website(path):
        if path.startswith("api/"):
            return jsonify(error="Not found"), 404
        if path and (UI_DIR / path).is_file():
            return send_from_directory(UI_DIR, path)
        if (UI_DIR / "index.html").exists():
            return send_from_directory(UI_DIR, "index.html")
        return jsonify(message="Agent Learn API is running. Build agent-learn-ui to serve the website here.")

    return app
