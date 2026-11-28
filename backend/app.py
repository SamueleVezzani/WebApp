import os
from flask import Flask, jsonify
import flask_cors

from extensions import db, migrate, login_manager, cache, ma, limiter
from models import User
from routes.auth import auth_bp
from routes.sheets import sheets_bp

app = Flask(__name__)
flask_cors.CORS(app)

app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key-cambia-in-produzione")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL",
    "postgresql+psycopg://sheets_user:dev_password@localhost:5432/sheets_db",
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["CACHE_TYPE"] = "SimpleCache"
app.config["CACHE_DEFAULT_TIMEOUT"] = 60

UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Inizializzazione delle estensioni da extensions.py
db.init_app(app)
migrate.init_app(app, db, render_as_batch=True)
login_manager.init_app(app)
cache.init_app(app)
ma.init_app(app)
limiter.init_app(app)

# Registrazione dei Blueprint
app.register_blueprint(auth_bp)
app.register_blueprint(sheets_bp)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@login_manager.unauthorized_handler
def unauthorized():
    return jsonify({"error": "Devi effettuare l'accesso per accedere a questa risorsa"}), 401


@app.errorhandler(429)
def rate_limit_handler(e):
    return jsonify({
        "error": "Troppe richieste effettuate. Riprova tra qualche istante."
    }), 429


if __name__ == "__main__": 
    app.run(debug=True)