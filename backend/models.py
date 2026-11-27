from flask_login import UserMixin
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from werkzeug.security import generate_password_hash, check_password_hash
import datetime
from extensions import db


class User(UserMixin, db.Model):
    # attributi
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True)
    email: Mapped[str] = mapped_column(unique=True)
    area: Mapped[str]
    bio: Mapped[str | None] = mapped_column(nullable=True)

    # contatori per valutare affidabilità user
    sheets_count: Mapped[int] = mapped_column(default=0)
    comments_count: Mapped[int] = mapped_column(default=0)  # numero di commenti fatti dall'utente
    reputation_score: Mapped[int] = mapped_column(default=0)

    # gestione password
    password_hash: Mapped[str]

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    # relazioni
    uploaded_sheets: Mapped[list["ExerciseSheet"]] = db.relationship("ExerciseSheet", back_populates="user",
                                                                     cascade="all, delete-orphan")
    downloaded_sheets: Mapped[list["SheetDownload"]] = db.relationship("SheetDownload", back_populates="user",
                                                                       cascade="all, delete-orphan")
    comments: Mapped[list["SheetComment"]] = db.relationship("SheetComment", back_populates="user",
                                                             cascade="all, delete-orphan")
    solution_ratings: Mapped[list["SolutionRating"]] = db.relationship("SolutionRating", back_populates="user",
                                                                       cascade="all, delete-orphan")


class ExerciseSheet(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"))

    # attributi
    title: Mapped[str]
    subject: Mapped[str]
    area: Mapped[str]  # 'università', 'superiori', 'concorsi', ecc
    category: Mapped[str]  # 'esercizi_pratici', 'simulazione_esame', 'domande_ripasso', ecc
    difficulty: Mapped[str]  # 'base', 'medio', 'esame'
    description: Mapped[str | None] = mapped_column(db.String(100),
                                                    nullable=True)  # breve descrizione di massimo 100 caratteri serve controllo python

    # file e metadati estratti automaticamente dal validator.py
    file_path: Mapped[str]
    file_hash: Mapped[str] = mapped_column(unique=True)  # SHA-256 anti-duplicato
    pages_count: Mapped[int] = mapped_column(default=0)
    is_scanned: Mapped[bool] = mapped_column(default=False)  # se è un documento scannerizzato

    # gestione soluzioni (nessuna soluzione oppure inclusa nel PDF principale o in un secondo PDF separato)
    has_solutions: Mapped[bool] = mapped_column(default=False)
    solution_file_path: Mapped[str | None] = mapped_column(nullable=True)
    solution_file_hash: Mapped[str | None] = mapped_column(unique=True, nullable=True)

    # statistiche e valutazioni
    solution_rating_avg: Mapped[float] = mapped_column(default=0.0)  # Media stelline (1.0 - 5.0)
    solution_ratings_count: Mapped[int] = mapped_column(default=0)  # Numero totale recensioni
    downloads_count: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime.datetime] = mapped_column(default=lambda: datetime.datetime.now(datetime.timezone.utc))

    # relazioni
    user: Mapped["User"] = db.relationship("User", back_populates="uploaded_sheets")
    downloaded_by: Mapped[list["SheetDownload"]] = db.relationship("SheetDownload", back_populates="sheet",
                                                                   cascade="all, delete-orphan")
    comments: Mapped[list["SheetComment"]] = db.relationship("SheetComment", back_populates="sheet",
                                                             cascade="all, delete-orphan")
    ratings: Mapped[list["SolutionRating"]] = db.relationship("SolutionRating", back_populates="sheet",
                                                              cascade="all, delete-orphan")


class SheetDownload(db.Model):
    # attributi
    id: Mapped[int] = mapped_column(primary_key=True)
    downloaded_at: Mapped[datetime.datetime] = mapped_column(default=lambda: datetime.datetime.now(datetime.timezone.utc))
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"))
    sheet_id: Mapped[int] = mapped_column(ForeignKey("exercise_sheet.id"))

    # Relazioni
    user: Mapped["User"] = db.relationship("User", back_populates="downloaded_sheets")
    sheet: Mapped["ExerciseSheet"] = db.relationship("ExerciseSheet", back_populates="downloaded_by")


class SheetComment(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    sheet_id: Mapped[int] = mapped_column(ForeignKey("exercise_sheet.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"))

    # consiglio, parere personale o chiarimento esclusivamente testuale
    body: Mapped[str] = mapped_column(
        db.String(2000))  # circa 300 parole in italiano e serve controllo python per questo
    exercise_reference: Mapped[str | None] = mapped_column(nullable=True)  # es "Esercizio 3, punto b"
    created_at: Mapped[datetime.datetime] = mapped_column(default=lambda: datetime.datetime.now(datetime.timezone.utc))

    # relazioni
    sheet: Mapped["ExerciseSheet"] = db.relationship("ExerciseSheet", back_populates="comments")
    user: Mapped["User"] = db.relationship("User", back_populates="comments")


class SolutionRating(db.Model):
    __table_args__ = (
        db.UniqueConstraint("user_id", "sheet_id", name="uq_user_sheet_rating"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"))
    sheet_id: Mapped[int] = mapped_column(ForeignKey("exercise_sheet.id"))

    rating: Mapped[int]  # Da 1 a 5 "stelline"
    created_at: Mapped[datetime.datetime] = mapped_column(default=lambda: datetime.datetime.now(datetime.timezone.utc))

    # relazioni
    user: Mapped["User"] = db.relationship("User", back_populates="solution_ratings")
    sheet: Mapped["ExerciseSheet"] = db.relationship("ExerciseSheet", back_populates="ratings")
