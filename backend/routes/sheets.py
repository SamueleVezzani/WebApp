from flask import Blueprint, request, jsonify, current_app, send_file
from flask_login import login_user, logout_user, login_required, current_user
from backend.extensions import db, limiter
from backend.models import User, ExerciseSheet
from backend.schemas import user_schema, sheets_schema, sheet_schema
from backend.validator import validate_pdf
from sqlalchemy import case, func, or_ 
from sqlalchemy.exc import SQLAlchemyError
import os, pymupdf, io, uuid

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

def _resolve_upload_file_path(relative_path: str | None) -> str | None:
    if not relative_path:
        return None

    upload_dir = os.path.abspath(current_app.config["UPLOAD_FOLDER"])
    full_path = os.path.abspath(os.path.join(upload_dir, relative_path))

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

    if sheet is None: return jsonify({"error": "Scheda non trovata"}), 404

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
        io.BytesIO(png_data),
        mimetype="image/png",
        as_attachment=False,
        download_name=f"preview_{sheet.id}.png",
    )
    response.headers["Cache-Control"] = "public, max-age=3600" #posso riaprire un'anteprima senza rifare la richiesta get perché è rimasta in cache
    return response


@sheets_bp.route("/sheets/<int:sheet_id>/download", methods=["GET"])
@limiter.limit("30 per minute")
@login_required
def download_sheet(sheet_id:int):
    sheet=db.session.get(ExerciseSheet, sheet_id)
    if sheet is None: return jsonify({"error": "Scheda non trovata"}), 404

    pdf_path = _get_sheet_pdf_path(sheet)

    if pdf_path is None: return jsonify({"error": "Percorso non trovato"}), 404

    try:
        sheet.downloads_count= (sheet.downloads_count or 0) + 1
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"error": "Errore durante l'aggiornamento del contatore"}), 500 

    safe_title = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in (sheet.title or "scheda")).strip("_")

    filename = f"{safe_title or f'scheda_{sheet.id}'}.pdf"

    return send_file(
        pdf_path,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )


@sheets_bp.route("/sheets/upload", methods=["POST"])
@login_required
@limiter.limit("10 per minute")
def upload_sheets():
    uploaded_file = request.files.get("file")
    if uploaded_file is None or not uploaded_file.filename:
        return jsonify({"error": "Nessun file PDF selezionato"}), 400

    if not uploaded_file.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Sono accettati solo file con estensione .pdf"}), 400

    title = (request.form.get("title") or "").strip()
    area = (request.form.get("area") or "").strip()
    subject = (request.form.get("subject") or "").strip()
    category = (request.form.get("category") or "").strip()
    difficulty = (request.form.get("difficulty") or "").strip().lower()
    description_raw = (request.form.get("description") or "").strip()
    keywords = (request.form.get("keywords") or "").strip() or None
    has_solutions = _parse_bool(request.form.get("has_solutions"))
    is_scanned = _parse_bool(request.form.get("is_scanned"))

    if (
        not title
        or not area
        or not subject
        or not category
        or not difficulty
        or has_solutions is None
        or is_scanned is None
    ):
        return jsonify({
            "error": "Campi obbligatori mancanti o non validi"
        }), 400

    if len(description_raw) > 100:
        return jsonify({"error": "La descrizione non può superare i 100 caratteri"}), 400
    description = description_raw or None

    try:
        pdf_info = validate_pdf(uploaded_file)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    existing_sheet = db.session.execute(
        db.select(ExerciseSheet).where(ExerciseSheet.file_hash == pdf_info["file_hash"])).scalar_one_or_none()
    
    if existing_sheet is not None:
        return jsonify({"error": "Questo file PDF è già stato caricato"}), 409

    uploaded_file.stream.seek(0)
    pdf_bytes = uploaded_file.read()

    upload_dir = os.path.abspath(current_app.config["UPLOAD_FOLDER"])
    os.makedirs(upload_dir, exist_ok=True)

    stored_filename = f"{uuid.uuid4().hex}.pdf"
    full_path = os.path.join(upload_dir, stored_filename)

    try:
        with open(full_path, "wb") as f:
            f.write(pdf_bytes)
    except OSError:
        return jsonify({"error": "Errore nel salvataggio del file su disco"}), 500

    new_sheet = ExerciseSheet(
        user_id=current_user.id,
        title=title,
        area=area,
        subject=subject,
        category=category,
        difficulty=difficulty,
        keywords=keywords,
        description=description,
        file_path=stored_filename,
        file_hash=pdf_info["file_hash"],
        pages_count=pdf_info["pages_count"],
        is_scanned=is_scanned,
        has_solutions=has_solutions,
        solution_file_path=None,
        solution_file_hash=None,
        downloads_count=0,
    )

    try:
        db.session.add(new_sheet)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        if os.path.exists(full_path):
            os.remove(full_path)
        return jsonify({"error": "Errore durante il salvataggio della scheda nel database"}), 500

    return jsonify(sheet_schema.dump(new_sheet)), 201


@sheets_bp.route("/sheets/<int:sheet_id>/delete", methods=["DELETE"])
@login_required
@limiter.limit("20 per minute")
def delete_sheet(sheet_id:int):
    sheet = db.session.get(ExerciseSheet, sheet_id)
    if sheet is None:
        return jsonify({"error": "Scheda non trovata"}), 404

    if sheet.user_id != current_user.id:
        return jsonify({"error": "Non hai i permessi per eliminare questa scheda"}), 403

    main_pdf_path = _get_sheet_pdf_path(sheet)
    solution_pdf_path = _resolve_upload_file_path(sheet.solution_file_path)

    try:
        db.session.delete(sheet)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"error": "Errore durante l'eliminazione della scheda"}), 500


    for path in (main_pdf_path, solution_pdf_path):
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass

    return jsonify({"message": "Scheda eliminata con successo", "id": sheet_id}), 200