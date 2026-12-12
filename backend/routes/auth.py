from flask import Blueprint, request, jsonify, current_app
from flask_login import login_user, logout_user, login_required, current_user
from backend.extensions import db, limiter, cache
from backend.models import User, SheetDownload, ExerciseSheet, SheetComment, SolutionRating
from backend.reputation import recalculate_sheet_rating, recalculate_users
from backend.constants import ALLOWED_AREAS, AREAS_ERROR, MAX_BIO_LENGTH
from backend.schemas import user_schema, sheet_schema
from sqlalchemy.exc import SQLAlchemyError
import os

auth_bp = Blueprint("auth", __name__, url_prefix="/api")


@auth_bp.route("/register", methods=["POST"])
@limiter.limit("5 per hour")
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Corpo della richiesta non valido (atteso JSON)"}), 400

    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    area = (data.get("area") or "").strip()
    bio = (data.get("bio") or "").strip() or None

    if not username or not email or not password or not area:
        return jsonify({"error": "username, email, area e password sono obbligatori"}), 400

    if len(password) < 8:
        return jsonify({"error": "la password deve essere lunga almeno 8 caratteri"}), 400

    if area not in ALLOWED_AREAS:
        return jsonify({"error": AREAS_ERROR}), 400

    if bio and len(bio) > MAX_BIO_LENGTH:
        return jsonify({"error": f"La bio non può superare i {MAX_BIO_LENGTH} caratteri"}), 400

    existing_user_username = db.session.execute(
        db.select(User).filter_by(username=username)
    ).scalar_one_or_none()

    existing_user_email = db.session.execute(
        db.select(User).filter_by(email=email)
    ).scalar_one_or_none()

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
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Corpo della richiesta non valido (atteso JSON)"}), 400

    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "Email e password sono obbligatorie"}), 400

    user = db.session.execute(
        db.select(User).filter_by(email=email)
    ).scalar_one_or_none()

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
def me():
    if not current_user.is_authenticated:
        return jsonify({"user": None}), 200
    return jsonify({"user": user_schema.dump(current_user)}), 200 # wrapper perché nel caso di utente non loggato può essere {user:null}


@auth_bp.route("/me/profile", methods=["PATCH"])
@login_required
def update_profile():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Corpo della richiesta non valido (atteso JSON)"}), 400

    has_bio = "bio" in data
    has_area = "area" in data

    if not has_bio and not has_area:
        return jsonify({"error": "Specifica almeno 'bio' o 'area' da aggiornare"}), 400

    if has_bio:
        if data["bio"] is None:
            current_user.bio = None
        elif isinstance(data["bio"], str):
            bio_clean = data["bio"].strip()
            if len(bio_clean) > MAX_BIO_LENGTH:
                return jsonify({"error": f"La bio non può superare i {MAX_BIO_LENGTH} caratteri"}), 400
            current_user.bio = bio_clean or None
        else:
            return jsonify({"error": "Il campo 'bio' deve essere una stringa o null"}), 400

    if has_area:
        if not isinstance(data["area"], str):
            return jsonify({"error": "Il campo 'area' deve essere una stringa"}), 400
        area_clean = data["area"].strip()
        if not area_clean:
            return jsonify({"error": "Il campo 'area' non può essere vuoto"}), 400
        if area_clean not in ALLOWED_AREAS:
            return jsonify({"error": AREAS_ERROR}), 400
        current_user.area = area_clean

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"error": "Errore durante il salvataggio del profilo"}), 500

    return jsonify(user_schema.dump(current_user)), 200


@auth_bp.route("/me", methods=["DELETE"])
@login_required
@limiter.limit("5 per minute")  # limita i tentativi di indovinare la password
def delete_user():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Corpo della richiesta non valido (atteso JSON)"}), 400

    password = data.get("password")
    if not isinstance(password, str) or not password:
        return jsonify({"error": "Inserisci la password per confermare l'eliminazione"}), 400

    if not current_user.check_password(password):
        return jsonify({"error": "Password non corretta"}), 403

    upload_folder = current_app.config["UPLOAD_FOLDER"]
    files_to_remove = []

    for sheet in current_user.uploaded_sheets:
        if sheet.file_path:
            files_to_remove.append(os.path.join(upload_folder, sheet.file_path))
            stem = os.path.splitext(os.path.basename(sheet.file_path))[0]
            files_to_remove.append(os.path.join(upload_folder, "thumbs", f"{stem}.png"))
        if sheet.solution_file_path:
            files_to_remove.append(os.path.join(upload_folder, sheet.solution_file_path))

    user_id = current_user.id
    user_to_delete = db.session.get(User, user_id)

    # Schede di altri che l'utente aveva votato: i suoi voti spariscono, quindi media e reputazione degli autori cambiano
    rated_sheets = db.session.execute(
        db.select(ExerciseSheet)
        .join(SolutionRating, SolutionRating.sheet_id == ExerciseSheet.id)
        .where(SolutionRating.user_id == user_id, ExerciseSheet.user_id != user_id)
    ).scalars().all()

    # Utenti che avevano commentato le schede dell'utente: quei commenti spariscono con le schede
    commenter_ids = set(
        db.session.execute(
            db.select(SheetComment.user_id)
            .join(ExerciseSheet, ExerciseSheet.id == SheetComment.sheet_id)
            .where(ExerciseSheet.user_id == user_id)
            .distinct()
        ).scalars()
    )

    affected_user_ids = ({s.user_id for s in rated_sheets} | commenter_ids) - {user_id}

    try:
        db.session.delete(user_to_delete)
        db.session.flush()
        for sheet in rated_sheets:
            recalculate_sheet_rating(sheet)
        recalculate_users(affected_user_ids)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"error": "Errore durante l'eliminazione dell'utente"}), 500

    logout_user()
    cache.clear()

    for path in files_to_remove:
        try:
            if os.path.exists(path):
                os.remove(path)
        except OSError:
            pass

    return jsonify({"message": "Utente e relativi dati eliminati"}), 200


@auth_bp.route("/me/downloads", methods=["GET"])
@login_required
def my_downloads():
    downloads = (
        db.session.execute(
            db.select(SheetDownload)
            .where(SheetDownload.user_id == current_user.id)
            .order_by(SheetDownload.downloaded_at.desc())
            .limit(20)
        )
        .scalars()
        .all()
    )

    items = []
    for d in downloads:
        if d.sheet is not None:
            items.append({
                "download_id": d.id,
                "downloaded_at": d.downloaded_at.isoformat() if d.downloaded_at else None,
                "sheet": sheet_schema.dump(d.sheet),
            })

    return jsonify({"items": items}), 200