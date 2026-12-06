import os
from flask import Flask, jsonify, render_template, send_from_directory
import flask_cors

from backend.extensions import db, migrate, login_manager, cache, ma, limiter
from backend.models import User, ExerciseSheet  # noqa: F401 (necessario per Alembic)
from backend.routes.auth import auth_bp
from backend.routes.sheets import sheets_bp
from backend.routes.interactions import interactions_bp


def create_app():
    
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    template_folder = os.path.join(project_root, "templates")

    app = Flask(__name__, template_folder=template_folder)
    flask_cors.CORS(app)

    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key-cambia-in-produzione")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL",
        "postgresql+psycopg://sheets_user:dev_password@localhost:5432/sheets_db",
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["CACHE_TYPE"] = "SimpleCache"
    app.config["CACHE_DEFAULT_TIMEOUT"] = 60

    # nella root del progetto (una cartella sopra backend/)
    upload_folder = os.path.join(project_root, "uploads")
    os.makedirs(upload_folder, exist_ok=True)
    app.config["UPLOAD_FOLDER"] = upload_folder

    # inizializzazione estensioni
    db.init_app(app)
    migrate.init_app(app, db, render_as_batch=True)
    login_manager.init_app(app)
    cache.init_app(app)
    ma.init_app(app)
    limiter.init_app(app)

    # blueprint
    app.register_blueprint(auth_bp)
    app.register_blueprint(sheets_bp)
    app.register_blueprint(interactions_bp)

    #frontend_dir = os.path.abspath(os.path.join(app.root_path, "..", "frontend"))

    @app.route("/robots.txt")
    def robots_txt():
        return send_from_directory(app.static_folder, "robots.txt", mimetype="text/plain")

    @app.route("/llms.txt")
    def llms_txt():
        return send_from_directory(app.static_folder, "llms.txt", mimetype="text/plain; charset=utf-8")

    @app.route("/ai-catalog.json")
    @app.route("/.well-known/ai-catalog.json")
    def ai_catalog_json():
        return send_from_directory(app.static_folder, "ai-catalog.json", mimetype="application/json")

    DIST = os.path.join(app.static_folder, "dist")

    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def frontend(path):
        if path.startswith("api/") or path.startswith("static/"):
            return ("Not found", 404)
        return send_from_directory(DIST, "index.html")

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @login_manager.unauthorized_handler
    def unauthorized():
        return jsonify({"error": "Devi effettuare l'accesso per accedere a questa risorsa"}), 401

    @app.errorhandler(429)
    def rate_limit_handler(e):
        return jsonify({"error": "Troppe richieste effettuate. Riprova tra qualche istante."}), 429

    return app