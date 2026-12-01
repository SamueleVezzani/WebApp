from backend.models import User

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


def recalculate_user_reputation(user: User | None) -> int:
    if user is None:
        return 0

    sheets_points = (user.sheets_count or 0) * 5
    comments_points = (user.comments_count or 0) * 3
    ratings_points = sum(
        _rating_bonus_per_sheet(sheet.solution_rating_avg, sheet.solution_ratings_count)
        for sheet in user.uploaded_sheets
    )

    user.reputation_score = max(0, sheets_points + comments_points + ratings_points)
    return user.reputation_score