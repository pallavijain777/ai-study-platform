"""Chat, documents, course builder, notes, flashcards, mind maps and quizzes."""
import io
import re
from pathlib import Path

from flask import Blueprint, abort, g, jsonify, request, send_file
from werkzeug.utils import secure_filename

from agent_learn_api import db
from agent_learn_api.models import Chat, Deck, Document, MindMap, Note, Quiz, utcnow
from agent_learn_api.routes.common import body_text, mine, my_workspace, remove, signed_in, stream
from agent_learn_api.utils import agents, course, study
from agent_learn_api.utils.documents import UnreadableFile, make_chunks, material, read_file
from agent_learn_api.utils.pdf import notes_pdf

learn_bp = Blueprint("learn", __name__)


# --- Chat with the agents ---
@learn_bp.get("/workspaces/<int:wid>/chat")
@signed_in
def get_chat(wid):
    return jsonify([m.as_dict() for m in my_workspace(wid).messages])


@learn_bp.post("/workspaces/<int:wid>/chat")
@signed_in
def send_chat(wid):
    ws, text, user_id = my_workspace(wid), body_text("message", 4000), g.user.id
    # Citation numbers are dropped, because [1] in an old answer isn't passage [1] of the next one.
    history = [("human", m.content[:3000]) if m.role == "user" else ("ai", re.sub(r" ?\[\d+\]", "", m.content)[:3000]) for m in ws.messages[-8:]]
    subject = ws.name

    def events():
        trace = {}
        for event in agents.run(user_id=user_id, workspace_id=wid, subject=subject, question=text, history=history):
            if event["type"] == "step":
                trace[event["id"]] = event
            if event["type"] != "result":
                yield event
                continue
            # Saved only once the answer is complete, so a failed run leaves no half conversation.
            reply = Chat(role="assistant", content=event["answer"], trace=list(trace.values()),
                         sources=event["sources"], artifact=event["artifact"], workspace_id=wid)
            db.session.add_all([Chat(role="user", content=text, workspace_id=wid), reply])
            db.session.commit()
            yield {"type": "done", "message": reply.as_dict()}

    return stream(events())


@learn_bp.delete("/workspaces/<int:wid>/chat")
@signed_in
def clear_chat(wid):
    my_workspace(wid).messages = []
    db.session.commit()
    return jsonify(ok=True)


# --- Documents ---
@learn_bp.get("/workspaces/<int:wid>/documents")
@signed_in
def list_documents(wid):
    return jsonify([d.as_dict() for d in my_workspace(wid).documents])


@learn_bp.post("/workspaces/<int:wid>/documents")
@signed_in
def upload_document(wid):
    ws, file = my_workspace(wid), request.files.get("file")
    if not file or not file.filename:
        abort(400, "Please choose a file.")
    limit = 5 if g.user.is_guest else 30
    if len(ws.documents) >= limit:
        abort(400, f"This workspace already has {limit} documents. Delete one first.")
    name, data = secure_filename(file.filename) or "document", file.read()
    if "." not in name:
        name = "document" + Path(file.filename).suffix  # names written in another alphabet
    try:
        text, mime = read_file(g.user.id, name, data)
    except UnreadableFile as e:
        abort(400, str(e))
    doc = Document(filename=name[:255], mime=mime, data=data, text=text, chars=len(text), workspace_id=wid,
                   chunks=make_chunks(text))
    db.session.add(doc)
    db.session.commit()
    return jsonify(doc.as_dict()), 201


@learn_bp.get("/documents/<int:item_id>")
@signed_in
def preview_document(item_id):
    doc = mine(Document, item_id)
    return jsonify(doc.as_dict() | {"text": doc.text[:60_000]})


@learn_bp.get("/documents/<int:item_id>/file")
@signed_in
def download_document(item_id):
    doc = mine(Document, item_id)
    return send_file(io.BytesIO(doc.data), mimetype=doc.mime, as_attachment=True, download_name=doc.filename)


@learn_bp.delete("/documents/<int:item_id>")
@signed_in
def delete_document(item_id):
    return remove(Document, item_id)


@learn_bp.post("/documents/<int:item_id>/course")
@signed_in
def build_course(item_id):
    doc = mine(Document, item_id)
    return stream(course.build(g.user.id, doc.workspace_id, doc.text))


@learn_bp.post("/workspaces/<int:wid>/course")
@signed_in
def build_topic_course(wid):
    """A whole course from a typed topic: from the workspace's documents if they cover it, otherwise general knowledge."""
    my_workspace(wid)
    topic = body_text("topic", 200)
    return stream(course.build(g.user.id, wid, material(wid, [topic]), topic))


# --- Notes, flashcards and mind maps ---
@learn_bp.get("/workspaces/<int:wid>/notes")
@signed_in
def list_notes(wid):
    return jsonify([n.as_dict() for n in my_workspace(wid).notes])


@learn_bp.post("/workspaces/<int:wid>/notes")
@signed_in
def create_note(wid):
    my_workspace(wid)
    topic = body_text("topic", 200)
    out, origin = study.write_notes(g.user.id, topic, material(wid, [topic]))
    return _save(Note(title=out.title[:200], content=out.markdown, workspace_id=wid), origin)


@learn_bp.get("/notes/<int:item_id>/pdf")
@signed_in
def note_pdf(item_id):
    note = mine(Note, item_id)
    name = (secure_filename(note.title) or "notes") + ".pdf"
    return send_file(io.BytesIO(notes_pdf(note.title, note.content)), mimetype="application/pdf", as_attachment=True, download_name=name)


@learn_bp.delete("/notes/<int:item_id>")
@signed_in
def delete_note(item_id):
    return remove(Note, item_id)


@learn_bp.get("/workspaces/<int:wid>/decks")
@signed_in
def list_decks(wid):
    return jsonify([d.as_dict() for d in my_workspace(wid).decks])


@learn_bp.post("/workspaces/<int:wid>/decks")
@signed_in
def create_deck(wid):
    my_workspace(wid)
    topic = body_text("topic", 200)
    cards, origin = study.write_cards(g.user.id, topic, source=material(wid, [topic]))
    return _save(Deck(title=topic, cards=cards, workspace_id=wid), origin)


@learn_bp.delete("/decks/<int:item_id>")
@signed_in
def delete_deck(item_id):
    return remove(Deck, item_id)


@learn_bp.get("/workspaces/<int:wid>/mindmaps")
@signed_in
def list_mindmaps(wid):
    return jsonify([m.as_dict() for m in my_workspace(wid).mindmaps])


@learn_bp.post("/workspaces/<int:wid>/mindmaps")
@signed_in
def create_mindmap(wid):
    my_workspace(wid)
    topic = body_text("topic", 200)
    tree, origin = study.write_map(g.user.id, topic, material(wid, [topic]))
    return _save(MindMap(title=topic, tree=tree, workspace_id=wid), origin)


@learn_bp.delete("/mindmaps/<int:item_id>")
@signed_in
def delete_mindmap(item_id):
    return remove(MindMap, item_id)


def _save(row, from_material):
    """from_material is False when the uploads don't cover the topic, so the page can say general knowledge was used."""
    db.session.add(row)
    db.session.commit()
    return jsonify(row.as_dict() | {"from_material": from_material}), 201


# --- Quizzes ---
@learn_bp.get("/workspaces/<int:wid>/quizzes")
@signed_in
def list_quizzes(wid):
    return jsonify([q.as_dict() for q in my_workspace(wid).quizzes])


@learn_bp.post("/workspaces/<int:wid>/quizzes")
@signed_in
def create_quiz(wid):
    """Either {"topic": ...} for a new quiz, or {"adaptive": true, "focus": optional topic} to practise weak topics."""
    ws = my_workspace(wid)
    data, origin = request.get_json(silent=True) or {}, None
    if data.get("adaptive"):
        questions, focus = study.adaptive_questions(g.user.id, ws, only=body_text("focus", 120, required=False) or None)
        if not focus:
            abort(400, "Take one quiz first, so we know which topics to practise.")
        title = f"Practice: {focus[0]}" if len(focus) == 1 else "Practice: your weakest topics"
    else:
        title, focus = body_text("topic", 200), None
        questions, origin = study.write_questions(g.user.id, wid, title, [(None, "medium", 5)], material(wid, [title]))
    if not questions:
        abort(502, "The quiz didn't come out right. Please try again.")
    for i, q in enumerate(questions):
        q.position = i
    quiz = Quiz(title=title[:200], adaptive=bool(focus), focus=focus, workspace_id=wid, questions=questions)
    db.session.add(quiz)
    db.session.commit()
    return jsonify(quiz.as_dict(full=True) | {"from_material": origin}), 201


@learn_bp.get("/quizzes/<int:item_id>")
@signed_in
def get_quiz(item_id):
    return jsonify(mine(Quiz, item_id).as_dict(full=True))


@learn_bp.post("/quizzes/<int:item_id>/submit")
@signed_in
def submit_quiz(item_id):
    quiz = mine(Quiz, item_id)
    if quiz.submitted_at:
        abort(400, "This quiz has already been submitted.")
    raw = (request.get_json(silent=True) or {}).get("answers")
    answers = {int(k): str(v)[:2000] for k, v in raw.items() if k.isdigit() and v is not None} if isinstance(raw, dict) else {}
    result, now = study.grade(g.user.id, quiz.questions, answers), utcnow()
    for q in quiz.questions:
        q.given_answer, q.is_correct, q.answered_at = answers.get(q.id, ""), result[q.id], now
    quiz.submitted_at, quiz.score = now, round(100 * sum(result.values()) / len(result))
    db.session.commit()
    return jsonify(quiz.as_dict(full=True))


@learn_bp.post("/quizzes/<int:item_id>/retake")
@signed_in
def retake_quiz(item_id):
    old = mine(Quiz, item_id)
    questions = [q.copy() for q in old.questions]
    for i, q in enumerate(questions):
        q.position = i
    quiz = Quiz(title=old.title, adaptive=old.adaptive, focus=old.focus, workspace_id=old.workspace_id, questions=questions)
    db.session.add(quiz)
    db.session.commit()
    return jsonify(quiz.as_dict(full=True)), 201


@learn_bp.delete("/quizzes/<int:item_id>")
@signed_in
def delete_quiz(item_id):
    return remove(Quiz, item_id)
