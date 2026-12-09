"""Login checks, ownership checks and helpers shared by all routes."""
import json
import threading
import time
from functools import wraps

import jwt
from flask import Response, abort, current_app, g, jsonify, request, stream_with_context

from agent_learn_api import db
from agent_learn_api.models import User, Workspace

_hits, _hits_lock = {}, threading.Lock()


def signed_in(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = request.headers.get("Authorization", "").removeprefix("Bearer ")
        try:
            user_id = jwt.decode(token, current_app.config["SECRET_KEY"], algorithms=["HS256"])["user_id"]
        except jwt.InvalidTokenError:
            abort(401, "Please sign in.")
        g.user = db.session.get(User, user_id)
        if not g.user:
            abort(401, "Please sign in.")
        return fn(*args, **kwargs)
    return wrapper


def my_workspace(workspace_id) -> Workspace:
    ws = db.session.get(Workspace, workspace_id)
    if not ws or ws.user_id != g.user.id:
        abort(404, "Workspace not found.")
    return ws


def mine(model, item_id):
    """Load a row only if it sits in one of the signed-in user's workspaces."""
    row = db.session.get(model, item_id)
    if not row:
        abort(404, "Not found.")
    my_workspace(row.workspace_id)
    return row


def remove(model, item_id):
    db.session.delete(mine(model, item_id))
    db.session.commit()
    return jsonify(ok=True)


def body_text(name, limit, required=True) -> str:
    value = (request.get_json(silent=True) or {}).get(name)
    value = value.strip() if isinstance(value, str) else ""
    if required and not value:
        abort(400, f"Please enter a {name}.")
    if len(value) > limit:
        abort(400, f"Please keep the {name} under {limit} characters.")
    return value


def slow_down(action, limit, seconds):
    """Limit how often one IP address can do something."""
    key, now = (action, request.remote_addr), time.time()
    with _hits_lock:
        if len(_hits) > 10_000:
            _hits.clear()
        recent = [t for t in _hits.get(key, []) if now - t < seconds]
        if len(recent) >= limit:
            abort(429, "Too many attempts. Please wait a few minutes and try again.")
        _hits[key] = recent + [now]


def stream(events):
    """Send events to the browser as they happen, one JSON object per line."""
    from agent_learn_api.utils.ai import AIUnavailable

    def lines():
        try:
            for event in events:
                yield json.dumps(event) + "\n"
        except AIUnavailable as e:
            yield json.dumps({"type": "error", "error": str(e), "code": e.code}) + "\n"
        except Exception:
            db.session.rollback()
            current_app.logger.exception("Stream failed")
            yield json.dumps({"type": "error", "error": "Something went wrong. Please try again."}) + "\n"

    return Response(stream_with_context(lines()), mimetype="application/x-ndjson",
                    headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"})
