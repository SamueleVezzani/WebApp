from flask_sqlalchemy import SQLAlchemy

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timezone

db = SQLAlchemy()


class User(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True)
    email: Mapped[str] = mapped_column(unique=True)
    area: Mapped[str | None] = mapped_column(nullable=True)
    bio: Mapped[str | None] = mapped_column(nullable=True)
    password_hash: Mapped[str]

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    uploaded_notes: Mapped[list["NoteUpload"]] = db.relationship("NoteUpload", back_populates="user")
    downloaded_notes: Mapped[list["NoteDownload"]] = db.relationship("NoteDownload", back_populates="user",
                                                                     cascade="all, delete-orphan")
    reputation_score: Mapped[float] = mapped_column(default=0.0)


class NoteUpload(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('user.id'))
    title: Mapped[str]
    subject: Mapped[str]
    description: Mapped[str | None] = mapped_column(nullable=True)
    file_path: Mapped[str]
    downloads_count: Mapped[int] = mapped_column(default=0)
    quality_score: Mapped[float] = mapped_column(default=0.0)

    user: Mapped['User'] = db.relationship('User', back_populates='uploaded_notes')
    downloaded_by: Mapped[list["NoteDownload"]] = db.relationship("NoteDownload", back_populates="note",
                                                                  cascade="all, delete-orphan")
    ## in downloaded_by ho i record di NoteDowload scaricati dagli utenti


class NoteDownload(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"))
    note_id: Mapped[int] = mapped_column(ForeignKey("note_upload.id"))
    downloaded_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc))

    user: Mapped["User"] = db.relationship("User", back_populates="downloaded_notes")
    note: Mapped["NoteUpload"] = db.relationship("NoteUpload", back_populates="downloaded_by")
