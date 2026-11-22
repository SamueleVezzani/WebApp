from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from werkzeug.security import generate_password_hash, check_password_hash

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

    notes: Mapped[list['Note']] = db.relationship('Note', back_populates='user')
    reputation_score: Mapped[float] = mapped_column(default=0.0)


class Note(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('user.id'))
    user: Mapped['User'] = db.relationship('User', back_populates='notes')
    title: Mapped[str]
    subject: Mapped[str]
    description: Mapped[str | None] = mapped_column(nullable=True)
    file_path: Mapped[str]
    downloads_count: Mapped[int] = mapped_column(default=0.0)
    quality_score: Mapped[float] = mapped_column(default=0.0)
