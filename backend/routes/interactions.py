from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required
from sqlalchemy.exc import SQLAlchemyError
from backend.extensions import db, limiter
from backend.models import ExerciseSheet, SheetComment, SolutionRating
from backend.reputation import recalculate_sheet_rating, recalculate_user_reputation

interactions_bp = Blueprint("interactions", __name__, url_prefix="/api")


def _serialize_comment(c: SheetComment) -> dict:
    return {
        "id": c.id,
        "sheet_id": c.sheet_id,
        "user_id": c.user_id,
        "username": c.user.username if c.user else None,
        "body": c.body,
        "exercise_reference": c.exercise_reference,
        "created_at": c.created_at.isoformat() if c.created_at else None,
    }


@interactions_bp.route("/sheets/<int:sheet_id>/comments", methods=["GET"]) # mostra commenti
def get_sheet_comments(sheet_id: int):
    sheet = db.session.get(ExerciseSheet, sheet_id)
    if sheet is None:
        return jsonify({"error": "Scheda non trovata"}), 404

    comments = (
        db.session.execute(
            db.select(SheetComment)
            .where(SheetComment.sheet_id == sheet_id)
            .order_by(SheetComment.created_at.desc())
        )
        .scalars()
        .all() # estrae gli elementi dalla tupla e li converte in una lista
    )

    return jsonify([_serialize_comment(c) for c in comments]), 200


@interactions_bp.route("/sheets/<int:sheet_id>/comments", methods=["POST"]) # pubblicare commento
@login_required
@limiter.limit("20 per minute")
def create_sheet_comment(sheet_id: int):
    sheet = db.session.get(ExerciseSheet, sheet_id)
    if sheet is None:
        return jsonify({"error": "Scheda non trovata"}), 404

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Corpo della richiesta non valido (atteso JSON)"}), 400

    body = data.get("body")
    exercise_ref_raw = data.get("exercise_reference")

    if not isinstance(body, str) or not body.strip():
        return jsonify({"error": "Il commento non può essere vuoto"}), 400

    clean_body = body.strip()
    if len(clean_body) > 2000:
        return jsonify({"error": "Il commento non può superare i 2000 caratteri"}), 400

    clean_ref = None
    if exercise_ref_raw is not None:
        if not isinstance(exercise_ref_raw, str):
            return jsonify({"error": "Il riferimento all'esercizio deve essere una stringa"}), 400
        clean_ref = exercise_ref_raw.strip() or None
        if clean_ref and len(clean_ref) > 120:
            return jsonify({"error": "Il riferimento all'esercizio è troppo lungo"}), 400

    comment = SheetComment(
        sheet_id=sheet_id,
        user_id=current_user.id,
        body=clean_body,
        exercise_reference=clean_ref,
    )

    try:
        db.session.add(comment)
        recalculate_user_reputation(current_user)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"error": "Errore durante il salvataggio del commento"}), 500

    return jsonify(_serialize_comment(comment)), 201


@interactions_bp.route("/comments/<int:comment_id>", methods=["DELETE"]) # eliminare un proprio commento relativo a una scheda
@login_required
@limiter.limit("20 per minute")
def delete_comment(comment_id: int):
    comment = db.session.get(SheetComment, comment_id)
    if comment is None:
        return jsonify({"error": "Commento non trovato"}), 404

    if comment.user_id != current_user.id:
        return jsonify({"error": "Non hai i permessi per eliminare questo commento"}), 403

    try:
        db.session.delete(comment)
        recalculate_user_reputation(current_user)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"error": "Errore durante l'eliminazione del commento"}), 500

    return jsonify({"message": "Commento eliminato", "id": comment_id}), 200


@interactions_bp.route("/sheets/<int:sheet_id>/rating", methods=["GET"])
def get_sheet_rating(sheet_id: int):
    sheet = db.session.get(ExerciseSheet, sheet_id)
    if sheet is None:
        return jsonify({"error": "Scheda non trovata"}), 404

    if not sheet.has_solutions:
        return jsonify({
            "sheet_id": sheet_id,
            "has_solutions": False,
            "average_rating": None,
            "ratings_count": 0,
            "user_rating": None,
        }), 200

    user_rating = None
    if current_user.is_authenticated:
        existing= db.session.execute(
            db.select(SolutionRating)
            .filter_by(sheet_id=sheet_id, user_id=current_user.id)
        ).scalar_one_or_none() # estrae dal Result l'oggetto SolutionRating
        if existing:
            user_rating = existing.rating

    return jsonify({
        "sheet_id": sheet_id,
        "has_solutions": True,
        "average_rating": round(sheet.solution_rating_avg, 2) if sheet.solution_rating_avg is not None else None, # media
        "ratings_count": sheet.solution_ratings_count or 0, # numero di voti
        "user_rating": user_rating, # voto personale dell'utente loggato
    }), 200


@interactions_bp.route("/sheets/<int:sheet_id>/rating", methods=["POST"])
@login_required
@limiter.limit("30 per minute")
def set_sheet_rating(sheet_id: int):
    sheet = db.session.get(ExerciseSheet, sheet_id)
    if sheet is None:
        return jsonify({"error": "Scheda non trovata"}), 404

    if not sheet.has_solutions:
        return jsonify({"error": "Non è possibile valutare una scheda priva di soluzioni"}), 400

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Corpo della richiesta non valido (atteso JSON)"}), 400

    rating_val = data.get("rating")

    if isinstance(rating_val, bool) or not isinstance(rating_val, int) or not (1 <= rating_val <= 5):
        return jsonify({"error": "Il voto deve essere un numero intero compreso tra 1 e 5"}), 400

    if sheet.user_id == current_user.id:
        return jsonify({"error": "Non puoi valutare una scheda caricata da te"}), 403

    existing= db.session.execute(
                db.select(SolutionRating)
                .filter_by(sheet_id=sheet_id, user_id=current_user.id)
            ).scalar_one_or_none()

    if existing is None:
        existing = SolutionRating(
            sheet_id=sheet_id,
            user_id=current_user.id,
            rating=rating_val,
        )
        db.session.add(existing)
    else:
        existing.rating = rating_val

    try:
        db.session.flush()
        recalculate_sheet_rating(sheet)
        recalculate_user_reputation(sheet.user)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"error": "Errore durante il salvataggio della valutazione"}), 500

    return jsonify({
        "sheet_id": sheet_id,
        "has_solutions": True,
        "user_rating": existing.rating,
        "average_rating": sheet.solution_rating_avg,
        "ratings_count": sheet.solution_ratings_count,
    }), 200