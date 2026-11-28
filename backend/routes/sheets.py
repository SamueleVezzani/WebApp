from flask import Blueprint, request, jsonify, current_app, send_file
from flask_login import login_user, logout_user, login_required, current_user
from backend.extensions import db, limiter
from backend.models import User, ExerciseSheet
from backend.schemas import user_schema, sheets_schema
from sqlalchemy import case, func, or_ 
from sqlalchemy.exc import SQLAlchemyError
import os, pymupdf

sheets_bp = Blueprint("sheets", __name__, url_prefix="/api")

def _parse_bool(value: str | None )-> bool | None:
    if value is None:
        return None
    
    normalized_value=value.strip().lower()

    if normalized_value in {"true", "1", "yes"}:
        return True
    if normalized_value in {"false", "0", "no"}:
        return False
    
    return None

def _get_sheet_pdf_path(sheet: ExerciseSheet) -> str | None:
    if not sheet.file_path:
        return None

    upload_dir = os.path.abspath(current_app.config["UPLOAD_FOLDER"])
    full_path = os.path.abspath(os.path.join(upload_dir, sheet.file_path))

    if not full_path.startswith(upload_dir + os.sep):
        return None
    if not os.path.isfile(full_path):
        return None

    return full_path


@sheets_bp.route("/sheets", methods=["GET"])
def list_sheets():
    MAX_Q_LENGTH = 200
    area=(request.args.get("area") or "").strip()
    subject=(request.args.get("subject") or "").strip()
    category=(request.args.get("category") or "").strip()
    has_solutions=_parse_bool(request.args.get("has_solutions"))
    q = (request.args.get("q") or "").strip()[:MAX_Q_LENGTH]
    
    page=max(request.args.get("page", default=1, type=int) or 1,1)
    per_page = min(max(request.args.get("per_page", 20, type=int) or 20, 1), 60)

    difficulty_rank = case(
        (func.lower(ExerciseSheet.difficulty) == "base", 1),
        (func.lower(ExerciseSheet.difficulty) == "medio", 2),
        (func.lower(ExerciseSheet.difficulty) == "esame", 3),
        else_=99,
    )
    
    stmt = db.select(ExerciseSheet)
    if area:
        stmt = stmt.where(ExerciseSheet.area == area)
    if subject:
        stmt = stmt.where(ExerciseSheet.subject == subject)
    if category:
        stmt = stmt.where(ExerciseSheet.category == category)
    if has_solutions is not None:
        stmt = stmt.where(ExerciseSheet.has_solutions.is_(has_solutions))
    if q:
        escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        stmt = stmt.where(
            or_(
                ExerciseSheet.title.ilike(pattern, escape="\\"),
                ExerciseSheet.description.ilike(pattern, escape="\\"),
                ExerciseSheet.subject.ilike(pattern, escape="\\"),
                ExerciseSheet.category.ilike(pattern, escape="\\"),
                ExerciseSheet.keywords.ilike(pattern, escape="\\"),
            )
        )

    sort = (request.args.get("sort") or "created_at_desc").strip().lower()

    if sort == "created_at_asc":
        stmt = stmt.order_by(ExerciseSheet.created_at.asc(), ExerciseSheet.id.asc())
    elif sort == "difficulty_asc":
        stmt = stmt.order_by(difficulty_rank.asc(), ExerciseSheet.created_at.desc(), ExerciseSheet.id.desc())
    elif sort == "difficulty_desc":
        stmt = stmt.order_by(difficulty_rank.desc(), ExerciseSheet.created_at.desc(), ExerciseSheet.id.desc())
    else:
        # Default: più recenti per prime ("created_at_desc" o qualsiasi valore non riconosciuto)
        stmt = stmt.order_by(ExerciseSheet.created_at.desc(), ExerciseSheet.id.desc())

    total = db.session.execute(
        db.select(func.count()).select_from(stmt.order_by(None).subquery())
    ).scalar_one()

    offset = (page - 1) * per_page
    rows = db.session.execute(
        stmt.offset(offset).limit(per_page)
    ).scalars().all()

    total_pages = (total + per_page - 1) // per_page if total > 0 else 1

    return jsonify({
        "items": sheets_schema.dump(rows),
        "page": page,
        "per_page": per_page,
        "total": total,
        "total_pages": total_pages,
    }), 200


@sheets_bp.route("/sheets/<int:sheet_id>/preview", methods=["GET"])
@limiter.limit("30 per minute")
def preview_sheet(sheet_id: int):
    sheet = db.session.get(ExerciseSheet, sheet_id)

    pdf_path = _get_sheet_pdf_path(sheet)
    if pdf_path is None:
        return jsonify({"error": "File PDF non disponibile"}), 404

    try:
        with pymupdf.open(pdf_path) as doc:
            if len(doc) == 0:
                raise ValueError("Il PDF non ha pagine") # questo controllo diventa superfluo nel momento in cui uso validator in uplaod_pdf
            first_page=doc[0]
            upscale = pymupdf.Matrix(1.5, 1.5)
            pixmap = first_page.get_pixmap(matrix=upscale, alpha=False)
            png_data: bytes = pixmap.tobytes("png")
    except Exception:
        return jsonify({"error": "Impossibile generare l'anteprima"}), 500

    png_data.seek(0)

    response = send_file(
        png_data,
        mimetype="image/png",
        as_attachment=False,
        download_name=f"preview_{sheet.id}.png",
    )
    response.headers["Cache-Control"] = "public, max-age=3600" #posso riaprire un'anteprima senza rifare la richiesta get perché è rimasta in cache
    return response