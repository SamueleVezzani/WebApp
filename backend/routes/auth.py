from flask import Blueprint, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from backend.extensions import db, limiter
from backend.models import User
from backend.schemas import user_schema
from sqlalchemy.exc import SQLAlchemyError

auth_bp = Blueprint("auth", __name__, url_prefix="/api")


@auth_bp.route("/register", methods=["POST"])
@limiter.limit("5 per hour")
def register():
    data = request.get_json(silent=True) or {}

    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    area = (data.get("area") or "").strip()
    bio = (data.get("bio") or "").strip() or None

    if not username or not email or not password or not area:
        return jsonify({"error": "username, email, area e password sono obbligatori"}), 400

    if len(password) < 8:
        return jsonify({"error": "la password deve essere lunga almeno 8 caratteri"}), 400

    if bio and len(bio)>300:
        return jsonify({"error":"la bio è troppo lunga"}), 400

    existing_user_username = User.query.filter_by(username=username).first()
    existing_user_email = User.query.filter_by(email=email).first()

    if existing_user_username:
        return jsonify({"error": "username già in uso"}), 409
    if existing_user_email:
        return jsonify({"error": "email già registrata"}), 409

    new_user = User(username=username, email=email, area=area, bio=bio)
    new_user.set_password(password)

    try:
        db.session.add(new_user)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"error": "Errore durante la registrazione dell'utente."}), 500

    login_user(new_user)  # fa il login del nuovo utente subito dopo la sua registrazione


    return jsonify({
        "message": "Registrazione completata con successo",
        "user": user_schema.dump(new_user)
    }), 201


@auth_bp.route("/login", methods=["POST"])
@limiter.limit("5 per minute")
def login():
    data = request.get_json(silent=True) or {}

    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "Email e password sono obbligatorie"}), 400

    user = User.query.filter_by(email=email).first()

    if not user or not user.check_password(password):
        return jsonify({"error": "email o password non validi"}), 401

    login_user(user)

    return jsonify({
        "message": "Login effettuato con successo.",
        "user": user_schema.dump(user)
    }), 200


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return jsonify({"message":"Logout effettuato con successo"}), 200


@auth_bp.route("/me", methods=["GET"])
@login_required
def me():
    return jsonify({"user": user_schema.dump(current_user)}), 200