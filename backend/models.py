from flask_login import UserMixin
from sqlalchemy import ForeignKey, String, CheckConstraint, DateTime, Index
from sqlalchemy.orm import Mapped, mapped_column
from werkzeug.security import generate_password_hash, check_password_hash
from backend.extensions import db
import datetime

class User(UserMixin, db.Model):
    __table_args__ = (
        db.Index("index_user_area_reputation", "area", "reputation_score"),
    )

    # attributi
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True)
    email: Mapped[str] = mapped_column(unique=True)
    area: Mapped[str] = mapped_column(index=True)
    bio: Mapped[str | None] = mapped_column(String(300), nullable=True)

    # contatori per valutare affidabilità user
    sheets_count: Mapped[int] = mapped_column(default=0)
    comments_count: Mapped[int] = mapped_column(default=0)  # numero di commenti fatti dall'utente
    reputation_score: Mapped[int] = mapped_column(default=0, index=True)

    # gestione password
    password_hash: Mapped[str]

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    # relazioni
    uploaded_sheets: Mapped[list["ExerciseSheet"]] = db.relationship("ExerciseSheet", back_populates="user", cascade="all, delete-orphan")
    downloaded_sheets: Mapped[list["SheetDownload"]] = db.relationship("SheetDownload", back_populates="user", cascade="all, delete-orphan")
    comments: Mapped[list["SheetComment"]] = db.relationship("SheetComment", back_populates="user", cascade="all, delete-orphan")
    solution_ratings: Mapped[list["SolutionRating"]] = db.relationship("SolutionRating", back_populates="user", cascade="all, delete-orphan")


class ExerciseSheet(db.Model):
    __table_args__ = (

        db.Index("index_sheet_filters", "area", "subject", "category", "difficulty"),
        db.Index("index_sheet_user_created", "user_id", "created_at"),

        CheckConstraint( 
            "(has_solutions.is(True)) OR (solution_file_path IS NULL AND solution_file_hash IS NULL)",
            name="check_sheet_solutions_consistency",
        ),
        CheckConstraint(
            "(solution_file_path IS NULL AND solution_file_hash IS NULL) OR "
            "(solution_file_path IS NOT NULL AND solution_file_hash IS NOT NULL)",
            name="check_sheet_solution_file_pair",
        ),
        Index(
            "index_exercise_sheets_search_trgm",
            "title",
            "description",
            "subject",
            "category",
            "keywords",
            postgresql_using="gin",
            postgresql_ops={
                "title": "gin_trgm_ops",
                "description": "gin_trgm_ops",
                "subject": "gin_trgm_ops",
                "category": "gin_trgm_ops",
                "keywords": "gin_trgm_ops",
            },
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), index=True)

    # attributi
    title: Mapped[str]= mapped_column(String(200))
    subject: Mapped[str] = mapped_column(index=True)
    area: Mapped[str] = mapped_column(index=True)  # 'università', 'superiori', 'concorsi', ecc
    category: Mapped[str] = mapped_column(index=True)  # 'esercizi_pratici', 'simulazione_esame', 'domande_ripasso', ecc
    difficulty: Mapped[str] = mapped_column(index=True)  # 'base', 'medio', 'esame'
    keywords = db.Column(String(255), nullable=True, index=True)
    description: Mapped[str | None] = mapped_column(String(100), nullable=True)  # breve descrizione di massimo 100 caratteri serve controllo python
    

    # file e metadati estratti automaticamente dal validator.py
    file_path: Mapped[str]
    file_hash: Mapped[str] = mapped_column(unique=True)  # SHA-256 anti-duplicato
    pages_count: Mapped[int] = mapped_column(default=0)
    is_scanned: Mapped[bool] = mapped_column(default=False)  # se è un documento scannerizzato

    # gestione soluzioni (nessuna soluzione, inclusa nel PDF principale o in un secondo PDF separato)
    has_solutions: Mapped[bool] = mapped_column(default=False, index=True)
    solution_file_path: Mapped[str | None] = mapped_column(nullable=True)
    solution_file_hash: Mapped[str | None] = mapped_column(unique=True, nullable=True)

    # statistiche e valutazioni
    solution_rating_avg: Mapped[float | None] = mapped_column(default=None)  # Media stelline (1.0 - 5.0)
    solution_ratings_count: Mapped[int] = mapped_column(default=0)  # Numero totale recensioni
    downloads_count: Mapped[int] = mapped_column(default=0, index=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.datetime.now(datetime.timezone.utc),
        index=True,
    )

    # relazioni
    user: Mapped["User"] = db.relationship("User", back_populates="uploaded_sheets")
    downloaded_by: Mapped[list["SheetDownload"]] = db.relationship("SheetDownload", back_populates="sheet", cascade="all, delete-orphan")
    comments: Mapped[list["SheetComment"]] = db.relationship("SheetComment", back_populates="sheet", cascade="all, delete-orphan")
    ratings: Mapped[list["SolutionRating"]] = db.relationship("SolutionRating", back_populates="sheet", cascade="all, delete-orphan")


class SheetDownload(db.Model):
    __table_args__ = (
        Index("index_download_sheet_time", "sheet_id", "downloaded_at"),
        Index("index_download_user_time", "user_id", "downloaded_at"),
    )

    # attributi
    id: Mapped[int] = mapped_column(primary_key=True)
    downloaded_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.datetime.now(datetime.timezone.utc),
        index=True,
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), index=True)
    sheet_id: Mapped[int] = mapped_column(ForeignKey("exercise_sheet.id"), index=True)

    # Relazioni
    user: Mapped["User"] = db.relationship("User", back_populates="downloaded_sheets")
    sheet: Mapped["ExerciseSheet"] = db.relationship("ExerciseSheet", back_populates="downloaded_by")


class SheetComment(db.Model):
    __table_args__ = (
        Index("index_comment_sheet_created", "sheet_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    sheet_id: Mapped[int] = mapped_column(ForeignKey("exercise_sheet.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), index=True)

    # consiglio, parere personale o chiarimento esclusivamente testuale
    body: Mapped[str] = mapped_column(String(2000))  # circa 300 parole in italiano e serve controllo python per questo
    exercise_reference: Mapped[str | None] = mapped_column(nullable=True)  # es "Esercizio 3, punto b"
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.datetime.now(datetime.timezone.utc),
        index=True,
    )

    # relazioni
    sheet: Mapped["ExerciseSheet"] = db.relationship("ExerciseSheet", back_populates="comments")
    user: Mapped["User"] = db.relationship("User", back_populates="comments")


class SolutionRating(db.Model):
    __table_args__ = (
        db.UniqueConstraint(
            "user_id", "sheet_id", 
            name="uq_user_sheet_rating"
        ),
        db.CheckConstraint(
            "(rating <=5 AND rating>=1)",
            name="check_rating_range"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), index=True)
    sheet_id: Mapped[int] = mapped_column(ForeignKey("exercise_sheet.id"), index=True)

    rating: Mapped[int]  # Da 1 a 5 "stelline"
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.datetime.now(datetime.timezone.utc)
    )

    # relazioni
    user: Mapped["User"] = db.relationship("User", back_populates="solution_ratings")
    sheet: Mapped["ExerciseSheet"] = db.relationship("ExerciseSheet", back_populates="ratings")