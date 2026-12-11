from flask import Blueprint, abort, g, jsonify

from agent_learn_api import db
from agent_learn_api.models import Quiz, Workspace, iso
from agent_learn_api.routes.common import body_text, my_workspace, signed_in
from agent_learn_api.samples import COURSES, open_sample_course
from agent_learn_api.utils.study import mastery

workspace_bp = Blueprint("workspace", __name__, url_prefix="/workspaces")


def _summary(ws):
    topics = mastery(ws.id)
    return {
        "id": ws.id, "name": ws.name, "is_sample": ws.is_sample, "created_at": iso(ws.created_at),
        "documents": len(ws.documents), "notes": len(ws.notes), "decks": len(ws.decks),
        "mindmaps": len(ws.mindmaps), "quizzes": len(ws.quizzes),
        "mastery": round(sum(t["percent"] for t in topics) / len(topics)) if topics else None,
        "weakest": topics[0]["topic"] if topics and topics[0]["weak"] else None,
    }


@workspace_bp.get("/")
@signed_in
def list_workspaces():
    rows = Workspace.query.filter_by(user_id=g.user.id).order_by(Workspace.id).all()
    return jsonify([_summary(ws) for ws in rows])


@workspace_bp.post("/")
@signed_in
def create_workspace():
    ws = Workspace(name=body_text("name", 80), user_id=g.user.id)
    db.session.add(ws)
    db.session.commit()
    return jsonify(_summary(ws)), 201


@workspace_bp.post("/samples/<key>")
@signed_in
def open_sample(key):
    if key not in COURSES:
        abort(404, "Sample course not found.")
    ws = open_sample_course(g.user, key)
    db.session.commit()
    return jsonify(_summary(ws))


@workspace_bp.get("/<int:workspace_id>")
@signed_in
def get_workspace(workspace_id):
    return jsonify(_summary(my_workspace(workspace_id)))


@workspace_bp.delete("/<int:workspace_id>")
@signed_in
def delete_workspace(workspace_id):
    db.session.delete(my_workspace(workspace_id))
    db.session.commit()
    return jsonify(ok=True)


@workspace_bp.get("/<int:workspace_id>/progress")
@signed_in
def progress(workspace_id):
    ws = my_workspace(workspace_id)
    done = Quiz.query.filter(Quiz.workspace_id == ws.id, Quiz.submitted_at.isnot(None)).order_by(Quiz.submitted_at).all()
    topics = mastery(ws.id)
    return jsonify(
        is_sample=ws.is_sample,
        topics=topics,
        scores=[{"id": q.id, "title": q.title, "score": q.score, "adaptive": q.adaptive, "date": iso(q.submitted_at)} for q in done],
        answered=sum(t["answers"] for t in topics),
        next=[t for t in topics if t["weak"]][:3],
    )
