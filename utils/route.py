from flask import Blueprint


bp = Blueprint('utils_root', __name__)

def register_route(app):
    app.register_blueprint(bp)