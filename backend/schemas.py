from extensions import ma
from models import User, ExerciseSheet, SheetComment


class UserSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = User
        exclude = ("password_hash",)
        dump_only = ("id", "reputation_score", "sheets_count", "comments_count")


class SheetSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = ExerciseSheet
        include_fk = True
        exclude = ("file_path", "solution_file_path")


class CommentSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = SheetComment
        include_fk = True


user_schema = UserSchema()
sheet_schema = SheetSchema()
sheets_schema = SheetSchema(many=True)
comment_schema = CommentSchema()
comments_schema = CommentSchema(many=True)