import re
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from flask import Blueprint, abort, current_app, g, jsonify, request
from flask_mail import Message

from agent_learn_api import bcrypt, db, mail
from agent_learn_api.models import User, VerificationCode, utcnow
from agent_learn_api.routes.common import body_text, signed_in, slow_down
from agent_learn_api.samples import add_sample_courses
from agent_learn_api.utils import ai

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
GUEST_HOURS = 48


def _session(user, status=200):
    expires = datetime.now(timezone.utc) + timedelta(days=5)
    token = jwt.encode({"user_id": user.id, "exp": expires}, current_app.config["SECRET_KEY"], algorithm="HS256")
    return jsonify(token=token, user=user.as_dict()), status


def _password():
    value = (request.get_json(silent=True) or {}).get("password")
    return value if isinstance(value, str) else ""


@auth_bp.post("/demo")
def demo():
    """One-click demo: a private guest account with its own copy of the sample courses."""
    slow_down("demo", 10, 3600)
    for old in User.query.filter(User.is_guest, User.created_at < utcnow() - timedelta(hours=GUEST_HOURS)).limit(20):
        db.session.delete(old)
    user = User(name="Guest", email=f"guest-{secrets.token_hex(8)}@guest.invalid", is_guest=True, is_verified=True)
    db.session.add(user)
    db.session.flush()
    add_sample_courses(user)
    db.session.commit()
    return _session(user, 201)


@auth_bp.post("/signup")
def signup():
    slow_down("signup", 10, 3600)
    name, email = body_text("name", 80), body_text("email", 120).lower()
    password = _password()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        abort(400, "Please enter a valid email address.")
    if not 8 <= len(password.encode()) <= 72:
        abort(400, "Use a password of 8 to 72 characters.")
    user = User.query.filter_by(email=email).first()
    if user and user.is_verified:
        abort(400, "That email already has an account. Sign in instead.")
    user = user or User(email=email)
    user.name, user.password = name, bcrypt.generate_password_hash(password).decode()
    db.session.add(user)

    if not current_app.config["MAIL_USERNAME"]:  # no email service set up: skip the code
        user.is_verified = True
        db.session.flush()
        add_sample_courses(user)
        db.session.commit()
        return _session(user, 201)

    code = f"{secrets.randbelow(10**6):06d}"
    db.session.merge(VerificationCode(email=email, code=code, attempts=0, expires_at=utcnow() + timedelta(minutes=10)))
    db.session.commit()
    try:
        mail.send(Message("Your Agent Learn code", sender=current_app.config["MAIL_USERNAME"], recipients=[email],
                          body=f"Your verification code is {code}. It works for 10 minutes."))
    except Exception:
        current_app.logger.exception("Verification email failed")
        abort(502, "We couldn't send the email. Please try again.")
    return jsonify(verify=True), 200


@auth_bp.post("/verify")
def verify():
    slow_down("verify", 20, 600)
    email, code = body_text("email", 120).lower(), body_text("code", 10)
    record = db.session.get(VerificationCode, email)
    if not record or record.expires_at < utcnow() or record.attempts >= 5:
        abort(400, "That code has expired. Please sign up again to get a new one.")
    if not secrets.compare_digest(record.code.encode(), code.encode()):
        record.attempts += 1
        db.session.commit()
        abort(400, "That code isn't right. Please check and try again.")
    user = User.query.filter_by(email=email).first_or_404()
    user.is_verified = True
    db.session.delete(record)
    add_sample_courses(user)
    db.session.commit()
    return _session(user, 201)


@auth_bp.post("/login")
def login():
    slow_down("login", 20, 600)
    user = User.query.filter_by(email=body_text("email", 120).lower(), is_verified=True).first()
    if not user or not user.password or not bcrypt.check_password_hash(user.password, _password()):
        abort(400, "The email or password isn't right.")
    return _session(user)


@auth_bp.get("/me")
@signed_in
def me():
    return jsonify(user=g.user.as_dict(), ai_enabled=ai.enabled(), web_enabled=bool(current_app.config["SERPER_API_KEY"]))
