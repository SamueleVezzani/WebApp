from flask import Flask, render_template
from flask_migrate import Migrate
from models import db, User

app = Flask(__name__)

app.config.from_mapping(SQLALCHEMY_DATABASE_URI="sqlite:///app.db")

db.init_app(app)
migrate = Migrate(app, db, render_as_batch=True)
