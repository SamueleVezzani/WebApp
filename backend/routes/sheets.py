from flask import Blueprint, request, jsonify, current_app, send_file
from flask_login import login_required, current_user
from backend.extensions import db, limiter, cache
from backend.models import ExerciseSheet, SheetComment, SheetDownload
from backend.schemas import sheets_schema, sheet_schema
from backend.validator import validate_pdf
from sqlalchemy import case, func, or_ 
from sqlalchemy.exc import SQLAlchemyError
import os, pymupdf, uuid
from backend.reputation import recalculate_user_reputation, recalculate_users
from backend.constants import (
    ALLOWED_AREAS,
    ALLOWED_CATEGORIES,
    ALLOWED_DIFFICULTIES,
    AREAS_ERROR,
    CATEGORIES_ERROR,
    DIFFICULTIES_ERROR,
    MAX_DESCRIPTION_LENGTH,
    MAX_KEYWORDS_LENGTH,
    MAX_SUBJECT_LENGTH,
    MAX_TITLE_LENGTH,
)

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


THUMBS_SUBDIR = "thumbs"

THUMB_WIDTH = 560
THUMB_QUALITY = 78


def _thumbnail_path(sheet: ExerciseSheet) -> str | None:
    """Percorso della preview JPEG su disco (stesso nome del PDF, in uploads/thumbs/)."""
    if not sheet.file_path:
        return None

    upload_dir = os.path.abspath(current_app.config["UPLOAD_FOLDER"])
    stem = os.path.splitext(os.path.basename(sheet.file_path))[0]
    return os.path.join(upload_dir, THUMBS_SUBDIR, f"{stem}.jpg")


def _ensure_thumbnail(sheet: ExerciseSheet) -> str | None:
    """Restituisce il percorso della preview JPEG, generandola (una sola volta) se manca."""
    thumb_path = _thumbnail_path(sheet)
    if thumb_path is None:
        return None
    if os.path.isfile(thumb_path):
        return thumb_path

    pdf_path = _get_sheet_pdf_path(sheet)
    if pdf_path is None:
        return None

    os.makedirs(os.path.dirname(thumb_path), exist_ok=True)
    tmp_path = f"{thumb_path}.{uuid.uuid4().hex}.tmp"
    try:
        with pymupdf.open(pdf_path) as doc:
            if len(doc) == 0:
                return None
            page = doc[0]
            page_width = max(float(page.rect.width), 1.0)
            zoom = min(THUMB_WIDTH / page_width, 2.0)
            pixmap = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
            pixmap.save(tmp_path, output="jpeg", jpg_quality=THUMB_QUALITY)
        os.replace(tmp_path, thumb_path)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        return None

    return thumb_path

@sheets_bp.route("/sheets", methods=["GET"])
@cache.cached(timeout=60, query_string=True, key_prefix="sheets_list")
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


@sheets_bp.route("/sheets/<int:sheet_id>", methods=["GET"])
def get_sheet(sheet_id: int):
    sheet = db.session.get(ExerciseSheet, sheet_id)
    if sheet is None:
        return jsonify({"error": "Scheda non trovata"}), 404

    data = sheet_schema.dump(sheet)
    data["has_solution_file"] = sheet.solution_file_path is not None
    return jsonify(data), 200


@sheets_bp.route("/sheets/<int:sheet_id>/preview", methods=["GET"])
@limiter.limit("300 per minute")  # il catalogo carica fino a 60 miniature per pagina; il costo ora è solo una lettura da disco
def preview_sheet(sheet_id: int):
    sheet = db.session.get(ExerciseSheet, sheet_id)

    if sheet is None: return jsonify({"error": "Scheda non trovata"}), 404

    if _get_sheet_pdf_path(sheet) is None:
        return jsonify({"error": "File PDF non disponibile"}), 404

    thumb_path = _ensure_thumbnail(sheet)
    if thumb_path is None:
        return jsonify({"error": "Impossibile generare l'anteprima"}), 500

    response = send_file(
        thumb_path,
        mimetype="image/jpeg",
        as_attachment=False,
        conditional=True,
    )
    response.headers["Cache-Control"] = "public, max-age=86400"  # il PDF di una scheda non cambia mai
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
        db.session.add(SheetDownload(user_id=current_user.id, sheet_id=sheet.id))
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


@sheets_bp.route("/sheets/<int:sheet_id>/solutions/download", methods=["GET"])
@limiter.limit("30 per minute")
@login_required
def download_solutions(sheet_id: int):
    sheet = db.session.get(ExerciseSheet, sheet_id)
    if sheet is None:
        return jsonify({"error": "Scheda non trovata"}), 404

    pdf_path = _resolve_upload_file_path(sheet.solution_file_path)
    if pdf_path is None:
        return jsonify({"error": "File delle soluzioni non disponibile"}), 404

    return send_file(
        pdf_path,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"soluzioni_scheda_{sheet.id}.pdf",
    )


def _hash_already_used(file_hash: str) -> bool:
    """True se il PDF è già presente, come traccia o come file di soluzioni."""
    stmt = db.select(ExerciseSheet.id).where(
        or_(ExerciseSheet.file_hash == file_hash, ExerciseSheet.solution_file_hash == file_hash)
    )
    return db.session.execute(stmt.limit(1)).first() is not None


def _remove_files(paths) -> None:
    for path in paths:
        if os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass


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

    if len(title) > MAX_TITLE_LENGTH:
        return jsonify({"error": f"Il titolo non può superare i {MAX_TITLE_LENGTH} caratteri"}), 400

    if len(subject) > MAX_SUBJECT_LENGTH:
        return jsonify({"error": f"La materia non può superare i {MAX_SUBJECT_LENGTH} caratteri"}), 400

    if keywords and len(keywords) > MAX_KEYWORDS_LENGTH:
        return jsonify({"error": f"Le parole chiave non possono superare i {MAX_KEYWORDS_LENGTH} caratteri"}), 400

    if len(description_raw) > MAX_DESCRIPTION_LENGTH:
        return jsonify({"error": f"La descrizione non può superare i {MAX_DESCRIPTION_LENGTH} caratteri"}), 400
    description = description_raw or None

    if area not in ALLOWED_AREAS:
        return jsonify({"error": AREAS_ERROR}), 400

    if category not in ALLOWED_CATEGORIES:
        return jsonify({"error": CATEGORIES_ERROR}), 400

    if difficulty not in ALLOWED_DIFFICULTIES:
        return jsonify({"error": DIFFICULTIES_ERROR}), 400

    # secondo PDF facoltativo con le soluzioni
    solution_file = request.files.get("solution_file")
    if solution_file is not None and not solution_file.filename:
        solution_file = None

    if solution_file is not None:
        if not has_solutions:
            return jsonify({"error": "Per allegare un file di soluzioni indica che la scheda le contiene"}), 400
        if not solution_file.filename.lower().endswith(".pdf"):
            return jsonify({"error": "Il file delle soluzioni deve avere estensione .pdf"}), 400

    try:
        pdf_info = validate_pdf(uploaded_file)
        solution_info = validate_pdf(solution_file) if solution_file is not None else None
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    if solution_info and solution_info["file_hash"] == pdf_info["file_hash"]:
        return jsonify({"error": "Il file delle soluzioni è identico a quello delle tracce"}), 400

    if _hash_already_used(pdf_info["file_hash"]):
        return jsonify({"error": "Questo file PDF è già stato caricato"}), 409

    if solution_info and _hash_already_used(solution_info["file_hash"]):
        return jsonify({"error": "Il file delle soluzioni è già stato caricato"}), 409

    upload_dir = os.path.abspath(current_app.config["UPLOAD_FOLDER"])
    os.makedirs(upload_dir, exist_ok=True)

    saved_paths = []

    def save_pdf(storage) -> str:
        storage.stream.seek(0)
        content = storage.read()
        filename = f"{uuid.uuid4().hex}.pdf"
        path = os.path.join(upload_dir, filename)
        saved_paths.append(path)
        with open(path, "wb") as f:
            f.write(content)
        return filename

    try:
        stored_filename = save_pdf(uploaded_file)
        solution_filename = save_pdf(solution_file) if solution_file is not None else None
    except OSError:
        _remove_files(saved_paths)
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
        solution_file_path=solution_filename,
        solution_file_hash=solution_info["file_hash"] if solution_info else None,
        downloads_count=0,
    )

    try:
        db.session.add(new_sheet)
        recalculate_user_reputation(current_user)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        _remove_files(saved_paths)
        return jsonify({"error": "Errore durante il salvataggio della scheda nel database"}), 500

    cache.clear()
    _ensure_thumbnail(new_sheet)  # best effort: se fallisce verrà rigenerata alla prima richiesta di preview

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
    thumb_path = _thumbnail_path(sheet)

    # Chi ha commentato questa scheda perde quei commenti (cascade): va ricalcolato anche lui
    commenter_ids = set(
        db.session.execute(
            db.select(SheetComment.user_id).where(SheetComment.sheet_id == sheet.id).distinct()
        ).scalars()
    )
    commenter_ids.discard(current_user.id)

    try:
        db.session.delete(sheet)
        db.session.flush()
        recalculate_user_reputation(current_user)
        recalculate_users(commenter_ids)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"error": "Errore durante l'eliminazione della scheda"}), 500

    cache.clear()

    if thumb_path and os.path.isfile(thumb_path):
        try:
            os.remove(thumb_path)
        except OSError:
            pass

    for path in (main_pdf_path, solution_pdf_path):
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass

    return jsonify({"message": "Scheda eliminata con successo", "id": sheet_id}), 200


@sheets_bp.route("/sheets/<int:sheet_id>", methods=["PATCH"])
@login_required
def update_sheet_metadata(sheet_id: int):
    sheet = db.session.get(ExerciseSheet, sheet_id)
    if sheet is None:
        return jsonify({"error": "Scheda non trovata"}), 404

    if sheet.user_id != current_user.id:
        return jsonify({"error": "Non hai i permessi per modificare questa scheda"}), 403

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return jsonify({"error": "Corpo della richiesta non valido (atteso JSON)"}), 400

    required_str_fields = {
        "title": MAX_TITLE_LENGTH,
        "subject": MAX_SUBJECT_LENGTH,
        "area": None,        # validata con la whitelist
        "category": None,    # validata con la whitelist
        "difficulty": None,  # validata con la whitelist
    }

    # per i campi a valori chiusi: (insieme ammesso, messaggio d'errore)
    choice_rules = {
        "area": (ALLOWED_AREAS, AREAS_ERROR),
        "category": (ALLOWED_CATEGORIES, CATEGORIES_ERROR),
        "difficulty": (ALLOWED_DIFFICULTIES, DIFFICULTIES_ERROR),
    }

    updated = False
    reset_ratings = False

    for field, max_len in required_str_fields.items():
        if field in data:
            val = data[field]
            if not isinstance(val, str) or not val.strip():
                return jsonify({"error": f"Il campo '{field}' deve essere una stringa non vuota"}), 400
            clean_val = val.strip()
            if max_len and len(clean_val) > max_len:
                return jsonify({"error": f"Il campo '{field}' supera il limite di {max_len} caratteri"}), 400
            
            if field == "difficulty":
                clean_val = clean_val.lower()

            if field in choice_rules:
                allowed_values, error_message = choice_rules[field]
                if clean_val not in allowed_values:
                    return jsonify({"error": error_message}), 400

            setattr(sheet, field, clean_val)
            updated = True

    optional_str_fields = {
        "keywords": MAX_KEYWORDS_LENGTH,
        "description": MAX_DESCRIPTION_LENGTH,
    }

    for field, max_len in optional_str_fields.items():
        if field in data:
            val = data[field]
            if val is None:
                setattr(sheet, field, None)
            elif isinstance(val, str):
                clean_val = val.strip()
                if len(clean_val) > max_len:
                    return jsonify({"error": f"Il campo '{field}' supera il limite di {max_len} caratteri"}), 400
                setattr(sheet, field, clean_val or None)
            else:
                return jsonify({"error": f"Il campo '{field}' deve essere una stringa o null"}), 400
            updated = True

    if "is_scanned" in data:
        if not isinstance(data["is_scanned"], bool):
            return jsonify({"error": "Il campo 'is_scanned' deve essere un booleano"}), 400
        sheet.is_scanned = data["is_scanned"]
        updated = True

    if "has_solutions" in data:
        if not isinstance(data["has_solutions"], bool):
            return jsonify({"error": "Il campo 'has_solutions' deve essere un booleano"}), 400
        # rispetta il CheckConstraint del DB ossia se c'è un file soluzioni allegato, has_solutions deve restare True
        if not data["has_solutions"] and sheet.solution_file_path is not None:
            return jsonify({
                "error": "Impossibile impostare has_solutions a False finché è presente un file soluzioni separato"
            }), 400
        # Se la scheda perde le soluzioni, i voti ricevuti non hanno più senso
        reset_ratings = sheet.has_solutions and not data["has_solutions"]
        sheet.has_solutions = data["has_solutions"]
        updated = True

    if not updated:
        return jsonify({"error": "Nessun campo valido da aggiornare"}), 400

    try:
        if reset_ratings:
            sheet.ratings.clear()  # delete-orphan elimina i voti dal DB
            sheet.solution_rating_avg = None
            sheet.solution_ratings_count = 0
            db.session.flush()
            recalculate_user_reputation(sheet.user)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"error": "Errore durante il salvataggio delle modifiche"}), 500

    cache.clear()

    return jsonify(sheet_schema.dump(sheet)), 200


@sheets_bp.route("/me/my_sheets", methods=["GET"])
@login_required
def get_my_sheets():
    rows = (
        db.session.execute(
            db.select(ExerciseSheet)
            .where(ExerciseSheet.user_id == current_user.id)
            .order_by(ExerciseSheet.created_at.desc(), ExerciseSheet.id.desc())
        )
        .scalars()
        .all()
    )
    return jsonify({"items": sheets_schema.dump(rows)}), 200