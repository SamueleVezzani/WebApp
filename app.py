import os
import uuid

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from flask_migrate import Migrate
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.utils import secure_filename

# Importiamo l'istanza db e i modelli definiti in models.py
from models import db, User, NoteUpload, NoteDownload

app = Flask(__name__)
CORS(app)

app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key-cambia-in-produzione")
app.config.from_mapping(SQLALCHEMY_DATABASE_URI="sqlite:///app.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

db.init_app(app)
migrate = Migrate(app, db, render_as_batch=True)


@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}

    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""
    area = data.get("area")
    bio = data.get("bio")

    if not username or not email or not password:
        return jsonify({"error": "username, email e password sono obbligatori"}), 400

    if User.query.filter((User.email == email) | (User.username == username)).first():
        return jsonify({"error": "Email o username già in uso"}), 409

    user = User(
        username=username,
        email=email,
        area=area,
        bio=bio
    )

    user.set_password(password)

    try:
        db.session.add(user)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"error": "Errore durante il salvataggio nel database"}), 500

    return jsonify({
        "message": "Utente registrato con successo",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "area": user.area
            ## la bio la posso inserire in un momento dopo la registrazione quindi non la inserisco qui
        }
    }), 201


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "Email e password sono obbligatorie"}), 400

    # Cerchiamo l'utente tramite email
    user = User.query.filter_by(email=email).first()

    # Verifichiamo che l'utente esista E che la password corrisponda all'hash salvato
    if not user or not user.check_password(password):
        return jsonify({"error": "Credenziali non valide"}), 401

    # Restituiamo i dati dell'utente a React (che li salverà nello state/localStorage)
    return jsonify({
        "message": "Login effettuato con successo",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "area": user.area,
            "bio": user.bio
        }
    }), 200


@app.route("/api/notes", methods=["GET"])
def get_notes():
    notes = NoteUpload.query.all()
    return jsonify([
        {
            "id": n.id,
            "title": n.title,
            "subject": n.subject,
            "description": n.description,
            "file_path": n.file_path,
            "downloads_count": n.downloads_count,
            "quality_score": n.quality_score,
            "author": n.user.username if n.user else None
        }
        for n in notes
    ]), 200


@app.route("/api/notes", methods=["POST"])
def upload_note():
    # Leggo i dati testuali dal FormData (non JSON!)
    user_id = request.form.get("user_id")
    title = (request.form.get("title") or "").strip()
    subject = (request.form.get("subject") or "").strip()
    description = (request.form.get("description") or "").strip()

    # Leggo il file PDF dal FormData
    file = request.files.get("file")

    # Validazione dei campi obbligatori
    if not user_id or not title or not subject or not file:
        return jsonify({"error": "user_id, title, subject e file sono obbligatori"}), 400

    if file.filename == "":
        return jsonify({"error": "Nessun file selezionato"}), 400

    # Controllo che l'estensione sia .pdf
    if not file.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Sono consentiti solo file in formato PDF"}), 400

    # Verifico che l'autore esista nel database
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "Utente non trovato"}), 404

    # Creo un nome sicuro e univoco per il file
    safe_name = secure_filename(file.filename)
    unique_filename = f"{uuid.uuid4().hex}_{safe_name}"

    # Salvo il PDF nella cartella uploads/
    save_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_filename)
    file.save(save_path)

    # Salvo i dati nel database (in file_path salvo il nome univoco)
    new_note = NoteUpload(
        user_id=user.id,
        title=title,
        subject=subject,
        description=description if description else None,
        file_path=unique_filename
    )

    # Carico tutto sul db
    try:
        db.session.add(new_note)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        # Se il database fallisce, elimino il file appena salvato
        if os.path.exists(save_path):
            os.remove(save_path)
        return jsonify({"error": "Errore durante il salvataggio dell'appunto"}), 500

    return jsonify({
        "message": "Appunto caricato con successo",
        "note": {
            "id": new_note.id,
            "title": new_note.title,
            "subject": new_note.subject,
            "file_path": new_note.file_path
        }
    }), 201


@app.route("/api/notes/<int:note_id>/download", methods=["POST"])
def download_note(note_id):
    data = request.get_json(silent=True) or {}
    user_id = data.get("user_id")

    if not user_id:
        return jsonify({"error": "user_id è obbligatorio"}), 400

    user = db.session.get(User, user_id)
    note = db.session.get(NoteUpload, note_id)

    if not user or not note:
        return jsonify({"error": "Utente o appunto non trovato"}), 404

    existing = NoteDownload.query.filter_by(user_id=user.id, note_id=note.id).first()

    try:
        if not existing:
            record = NoteDownload(user_id=user.id, note_id=note.id)
            db.session.add(record)
        note.downloads_count = (note.downloads_count or 0) + 1
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({"error": "Errore durante il salvataggio del download"}), 500

    return jsonify({
        "message": "Download registrato",
        "note_id": note.id,
        "downloads_count": note.downloads_count,
        "file_path": note.file_path
    }), 200


@app.route("/api/users/<int:user_id>/downloaded-notes", methods=["GET"])
def get_user_notes(user_id):
    user = db.session.get(User, user_id)

    if not user:
        return jsonify({"error": "Utente non trovato"}), 404

    items = [
        {
            "id": d.note.id,
            "title": d.note.title,
            "subject": d.note.subject,
            "description": d.note.description,
            "file_path": d.note.file_path,
            "downloads_count": d.note.downloads_count,
            "quality_score": d.note.quality_score,
            "author": d.note.user.username if d.note.user else None,
            "downloaded_at": d.downloaded_at.isoformat() if d.downloaded_at else None,
        }
        for d in user.downloaded_notes
        if d.note is not None
    ]

    return jsonify(items), 200


@app.route("/api/notes/<int:note_id>/file", methods=["GET"])
def get_note_file(note_id):
    note = db.session.get(NoteUpload, note_id)
    if not note:
        return jsonify({"error": "Appunto non trovato"}), 404

    # Invia il file fisico dalla cartella UPLOAD_FOLDER al browser dell'utente
    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        note.file_path,
        as_attachment=True
    )


if __name__ == "__main__":
    app.run(debug=True)
