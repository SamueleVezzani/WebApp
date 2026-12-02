from sqlalchemy import func
from backend.extensions import db
from backend.models import User, ExerciseSheet, SheetComment, SolutionRating


def _rating_bonus_per_sheet(avg_rating: float | None, ratings_count: int | None) -> int:
    if avg_rating is None or not ratings_count:
        return 0
    if avg_rating >= 4.5:
        return 20
    if avg_rating >= 3.5:
        return 15
    if avg_rating >= 2.5:
        return 10
    if avg_rating >= 1.5:
        return 5
    return 0


def recalculate_sheet_rating(sheet: ExerciseSheet) -> None:
    """Ricalcola media e numero di voti di una scheda contando i voti realmente presenti nel DB."""
    avg_val, total_votes = db.session.execute(
        db.select(func.avg(SolutionRating.rating), func.count(SolutionRating.id))
        .where(SolutionRating.sheet_id == sheet.id)
    ).one()
    sheet.solution_rating_avg = round(float(avg_val), 2) if avg_val is not None else None
    sheet.solution_ratings_count = total_votes


def recalculate_user_reputation(user: User | None) -> int:
    """Ricalcola contatori e reputazione di un utente partendo dai dati reali, le query fanno autoflush: eventuali add/delete già fatti nella sessione vengono
    quindi contati correttamente anche prima del commit."""
    
    if user is None:
        return 0

    user.sheets_count = db.session.scalar(
        db.select(func.count(ExerciseSheet.id)).where(ExerciseSheet.user_id == user.id)
    ) or 0
    user.comments_count = db.session.scalar(
        db.select(func.count(SheetComment.id)).where(SheetComment.user_id == user.id)
    ) or 0

    sheet_stats = db.session.execute(
        db.select(ExerciseSheet.solution_rating_avg, ExerciseSheet.solution_ratings_count)
        .where(ExerciseSheet.user_id == user.id)
    ).all()
    ratings_points = sum(_rating_bonus_per_sheet(avg, count) for avg, count in sheet_stats)

    user.reputation_score = max(
        0,
        user.sheets_count * 5 + user.comments_count * 3 + ratings_points,
    )
    return user.reputation_score


def recalculate_users(user_ids) -> None:
    """Ricalcola la reputazione di più utenti dati i loro id (quelli inesistenti vengono ignorati)."""
    for user_id in set(user_ids):
        recalculate_user_reputation(db.session.get(User, user_id))