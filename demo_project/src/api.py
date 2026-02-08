"""
API Endpoint Handler
"""

from flask import Flask, request, jsonify

app = Flask(__name__)

@app.route('/users', methods=['GET'])
def get_users():
    # TODO: Add pagination support
    # TODO: Add filtering by role
    users = fetch_all_users()
    return jsonify(users)

@app.route('/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    # FIXME: Handle case when user doesn't exist
    user = fetch_user_by_id(user_id)
    return jsonify(user)

@app.route('/users', methods=['POST'])
def create_user():
    # TODO(MEDIUM) @alice: Add input validation
    # TODO: Add duplicate username check
    data = request.json
    user = create_new_user(data)
    return jsonify(user), 201

@app.route('/login', methods=['POST'])
def login():
    # BUG: Session not being created properly - critical for production
    # TODO @charlie: Fix session management asap
    data = request.json
    # ... login logic ...
    pass

def fetch_all_users():
    # HACK: Temporary fix - should use ORM
    pass

def fetch_user_by_id(user_id):
    pass

def create_new_user(data):
    pass
