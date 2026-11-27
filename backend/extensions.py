from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_caching import Cache
from flask_marshmallow import Marshmallow
from flask_migrate import Migrate

db = SQLAlchemy()

migrate = Migrate()

login_manager = LoginManager()

cache = Cache()

ma = Marshmallow()

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200 per hour"],
    storage_uri="memory://"
)