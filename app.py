import flask
from flask import jsonify, send_from_directory, session, request
from config import Config
from src.services.auth_service import AuthService
from src.services.url_service import UrlService
from src.repository.mongo_repo import MongoRepository
from werkzeug.exceptions import BadRequest
import os
from functools import wraps


app = flask.Flask(__name__)
app.config.from_object(Config)


BASE_DIR = os.path.dirname(__file__)
FRONTEND_TEMPLATE_FOLDER = os.path.join(BASE_DIR, 'templates')
FRONTEND_STATIC_FOLDER = os.path.join(BASE_DIR, 'static')
FRONTEND_SCRIPTS_FOLDER = os.path.join(BASE_DIR, 'scripts')


app.static_folder = FRONTEND_STATIC_FOLDER
app.static_url_path = '/static'


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        return fn(*args, **kwargs)
    return wrapper

def current_user_id():
    return session.get('user_id')



@app.route('/')
def welcome():
    for page in ('welcome.html', 'index.html'):
        path = os.path.join(FRONTEND_TEMPLATE_FOLDER, page)
        if os.path.exists(path):
            return send_from_directory(FRONTEND_TEMPLATE_FOLDER, page)
    return jsonify({'message': 'Frontend not found.'}), 200

@app.route('/scripts/<path:filename>')
def frontend_scripts(filename):
    path = os.path.join(FRONTEND_SCRIPTS_FOLDER, filename)
    if os.path.exists(path):
        return send_from_directory(FRONTEND_SCRIPTS_FOLDER, filename)
    return flask.abort(404)

@app.route('/<path:page>')
def frontend_templates(page):
    if page.endswith('.html'):
        path = os.path.join(FRONTEND_TEMPLATE_FOLDER, page)
        if os.path.exists(path):
            return send_from_directory(FRONTEND_TEMPLATE_FOLDER, page)
    return flask.abort(404)



@app.route('/api/register', methods=['POST'])
def register():
    if 'user_id' in session:
        return flask.jsonify({'error': 'Already authenticated'}), 400

    data = request.get_json() or {}
    try:
        user_id = AuthService.register_user(
            data.get('username'),
            data.get('email'),
            data.get('password')
        )
        return flask.jsonify({'message': 'Registered successfully', 'user_id': user_id}), 201
    except BadRequest as e:
        return flask.jsonify({'error': str(e)}), 400

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    user_doc = AuthService.login_user(data.get('email'), data.get('password'))
    if user_doc:
        session['user_id'] = str(user_doc['_id'])
        return flask.jsonify({
            'message': 'Login successful',
            'user': {'id': str(user_doc['_id']), 'username': user_doc['username']}
        })
    return flask.jsonify({'error': 'Invalid credentials'}), 401

@app.route('/api/logout', methods=['POST'])
@login_required
def logout():
    session.pop('user_id', None)
    return flask.jsonify({'message': 'Logged out'})

@app.route('/api/shorten', methods=['POST'])
@login_required
def shorten():
    data = request.get_json() or {}
    try:
        short_code = UrlService.shorten_url(data.get('original_url'), current_user_id())
        short_url = f"http://localhost:5000/{short_code}"
        return flask.jsonify({'short_url': short_url, 'short_code': short_code}), 201
    except BadRequest as e:
        return flask.jsonify({'error': str(e)}), 400

@app.route('/api/history', methods=['GET'])
@login_required
def history():
    urls = UrlService.get_user_history(current_user_id())
    return flask.jsonify([{
        'id': str(url['_id']),
        'original_url': url['original_url'],
        'short_code': url['short_code'],
        'created_at': url['created_at'].strftime('%Y-%m-%d %H:%M'),
        'is_deleted': url['is_deleted']
    } for url in urls])

@app.route('/api/delete/<url_id>', methods=['POST'])
@login_required
def delete_url(url_id):
    try:
        UrlService.delete_url(url_id)
        return flask.jsonify({'message': 'URL deleted'})
    except BadRequest:
        return flask.jsonify({'error': 'Invalid URL ID'}), 400

@app.route('/<short_code>')
def redirect_short(short_code):
    original = MongoRepository.get_url_by_short_code(short_code)
    if original:
        return flask.redirect(original)
    flask.abort(404)

if __name__ == '__main__':
    app.run(port=5000, debug=False)