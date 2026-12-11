"""The ready-made courses every guest and new account gets. Needs no AI calls."""
import random
from datetime import timedelta
from functools import lru_cache
from pathlib import Path

from agent_learn_api import db
from agent_learn_api.models import Chunk, Deck, Document, MindMap, Note, Question, Quiz, Workspace, utcnow
from agent_learn_api.samples import biology, security
from agent_learn_api.utils.documents import MIMES
from agent_learn_api.utils.pdf import notes_pdf

COURSES = {"training": security, "school": biology}


def _plain(markdown):
    return markdown.replace("## ", "").replace("**", "")


@lru_cache
def _file(key):
    """The sample document as a file, made once per run because every guest gets the same one."""
    course = COURSES[key]
    if course.FILENAME.endswith(".pdf"):
        return notes_pdf(course.DOCUMENT_TITLE, course.DOCUMENT)
    return _plain(course.DOCUMENT).encode()


def _question(row, workspace_id, seed, **extra):
    topic, level, text, answer, wrong, why = row
    options = [answer, *wrong]
    random.Random(seed).shuffle(options)
    return Question(type="mcq", topic=topic, difficulty=level, text=text, options=options, answer=answer,
                    explanation=why, workspace_id=workspace_id, **extra)


def add_sample_course(user, key):
    """Adds one course to the session. The quiz history is sample data and is labelled that way in the app."""
    course, now = COURSES[key], utcnow()
    ws = Workspace(name=course.NAME, is_sample=True, user_id=user.id)
    db.session.add(ws)
    db.session.flush()
    plain = _plain(course.DOCUMENT)
    passages = [p.strip() for p in course.DOCUMENT.replace("**", "").split("## ") if p.strip()]
    ws.documents.append(Document(filename=course.FILENAME, mime=MIMES[Path(course.FILENAME).suffix], data=_file(key), text=plain,
                                 chars=len(plain), chunks=[Chunk(text=p) for p in passages]))
    ws.notes.append(Note(title=course.NOTES_TITLE, content=course.NOTES))
    ws.decks.append(Deck(title=course.CARDS_TITLE, cards=[{"topic": t, "front": f, "back": b} for t, f, b in course.CARDS]))
    ws.mindmaps.append(MindMap(title=course.NAME, tree=course.MAP))
    for title, days_ago, marks, rows in course.QUIZZES:
        when = now - timedelta(days=days_ago)
        quiz = Quiz(title=title, workspace_id=ws.id, created_at=when, submitted_at=when, score=100 * marks.count("1") // len(marks))
        for i, (row, mark) in enumerate(zip(rows, marks)):
            right = mark == "1"
            quiz.questions.append(_question(row, ws.id, i + days_ago, position=i, answered_at=when, is_correct=right,
                                            given_answer=row[3] if right else row[4][0]))
        db.session.add(quiz)
    for i, row in enumerate(course.BANK):
        db.session.add(_question(row, ws.id, i))
    return ws


def add_sample_courses(user):
    for key in COURSES:
        add_sample_course(user, key)


def open_sample_course(user, key):
    """The user's copy of a sample course. Makes a new one if they deleted it or joined before it existed."""
    ws = Workspace.query.filter_by(user_id=user.id, is_sample=True, name=COURSES[key].NAME).first()
    return ws or add_sample_course(user, key)
