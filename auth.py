from functools import wraps

from flask import session, jsonify, redirect, url_for, request
from werkzeug.security import generate_password_hash, check_password_hash

import models


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return check_password_hash(password_hash, password)


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return models.get_user_by_id(user_id)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            if request.path.startswith("/api/"):
                return jsonify(error="Not authenticated"), 401
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def role_required(role: str):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = current_user()
            if not user:
                if request.path.startswith("/api/"):
                    return jsonify(error="Not authenticated"), 401
                return redirect(url_for("login"))
            if user["role"] != role:
                return jsonify(error="Forbidden: insufficient role"), 403
            return view(*args, **kwargs)

        return wrapped

    return decorator
