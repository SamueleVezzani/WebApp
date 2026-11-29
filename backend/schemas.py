from backend.extensions import ma
from marshmallow import fields
from backend.models import User, ExerciseSheet, SheetComment


class UserSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = User
        exclude = ("password_hash",)
        dump_only = ("id", "reputation_score", "sheets_count", "comments_count")


class SheetCardSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = ExerciseSheet
        include_fk = True
        exclude = ("file_path", "file_hash", "solution_file_path", "solution_file_hash")

    user_username = fields.Function(lambda obj: obj.user.username if obj.user else None)
    has_separate_solution=fields.Function(lambda obj: bool(obj.solution_file_path))
    
class CommentSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = SheetComment
        include_fk = True

    username = fields.Function(lambda obj: obj.user.username if obj.user else None)

user_schema = UserSchema()
sheet_schema = SheetCardSchema()
sheets_schema = SheetCardSchema(many=True)
comment_schema = CommentSchema()
comments_schema = CommentSchema(many=True)