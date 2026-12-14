import os

from flask import Flask, render_template, request, redirect, url_for, session, jsonify

import models
from auth import hash_password, verify_password, current_user, login_required, role_required
from config import config

app = Flask(__name__)
app.secret_key = config.SECRET_KEY


# ------------------------------------------------------------------ pages ---

@app.route("/")
def index():
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    return redirect(url_for("dashboard") if user["role"] == "staff" else url_for("profile"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    user = models.get_user_by_username(username)

    if not user or not verify_password(password, user["password_hash"]):
        return render_template("login.html", error="Invalid username or password."), 401

    session.clear()
    session["user_id"] = user["id"]
    return redirect(url_for("dashboard") if user["role"] == "staff" else url_for("profile"))


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@role_required("staff")
def dashboard():
    return render_template("dashboard.html", user=current_user())


@app.route("/profile")
@role_required("student")
def profile():
    return render_template("profile.html", user=current_user())


# -------------------------------------------------------------------- api ---

@app.get("/api/me")
@login_required
def api_me():
    user = current_user()
    out = {"username": user["username"], "role": user["role"]}
    if user["role"] == "student":
        out["student_id"] = user["student_id"]
    return jsonify(out)


def _student_access_allowed(user, student_id: int) -> bool:
    if user["role"] == "staff":
        return True
    return user["role"] == "student" and user["student_id"] == student_id


@app.get("/api/students")
@role_required("staff")
def api_search_students():
    q = request.args.get("q", "")
    return jsonify(models.search_students(q))


@app.post("/api/students")
@role_required("staff")
def api_create_student():
    data = request.get_json(force=True) or {}
    required = ["first_name", "last_name", "email", "national_id", "financial_aid_amount"]
    missing = [f for f in required if not str(data.get(f, "")).strip()]
    if missing:
        return jsonify(error=f"Missing fields: {', '.join(missing)}"), 400

    new_id = models.create_student(
        first_name=data["first_name"],
        last_name=data["last_name"],
        email=data["email"],
        major=data.get("major", ""),
        national_id=data["national_id"],
        financial_aid_amount=data["financial_aid_amount"],
    )
    return jsonify(id=new_id), 201


@app.get("/api/students/<int:student_id>")
@login_required
def api_get_student(student_id):
    user = current_user()
    if not _student_access_allowed(user, student_id):
        return jsonify(error="Forbidden"), 403
    student = models.get_student(student_id)
    if not student:
        return jsonify(error="Not found"), 404
    return jsonify(student)


@app.put("/api/students/<int:student_id>")
@role_required("staff")
def api_update_student(student_id):
    data = request.get_json(force=True) or {}
    allowed = {
        "first_name", "last_name", "email", "major",
        "national_id", "financial_aid_amount",
    }
    fields = {k: v for k, v in data.items() if k in allowed}
    if not fields:
        return jsonify(error="No valid fields provided"), 400
    models.update_student(student_id, fields)
    return jsonify(ok=True)


@app.get("/api/students/<int:student_id>/transcript")
@login_required
def api_get_transcript(student_id):
    user = current_user()
    if not _student_access_allowed(user, student_id):
        return jsonify(error="Forbidden"), 403
    return jsonify(models.get_transcript(student_id))


@app.post("/api/students/<int:student_id>/grades")
@role_required("staff")
def api_add_grade(student_id):
    data = request.get_json(force=True) or {}
    for field in ("course_id", "term", "grade"):
        if not str(data.get(field, "")).strip():
            return jsonify(error=f"Missing field: {field}"), 400
    new_id = models.add_grade(student_id, data["course_id"], data["term"], data["grade"])
    return jsonify(id=new_id), 201


@app.get("/api/courses")
@role_required("staff")
def api_courses():
    return jsonify(models.list_courses())


if __name__ == "__main__":
    # Debug mode exposes an interactive debugger, so it is OFF unless explicitly enabled
    # for local development:  FLASK_DEBUG=1 python app.py
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", port=5000)
