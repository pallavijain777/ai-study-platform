"""Turns one document, or a typed topic, into a short course: notes first, then flashcards, mind map and quiz at the same time.
A long document is first read in parts, so the course covers all of it. A topic with no document behind it is written
from general knowledge, and the flashcards, mind map and quiz then follow the notes, so all four agree."""
import queue
import time
from concurrent.futures import ThreadPoolExecutor

from flask import current_app

from agent_learn_api import db
from agent_learn_api.models import Deck, MindMap, Note, Quiz
from agent_learn_api.utils import ai, study
from agent_learn_api.utils.documents import parts


def build(user_id, workspace_id, text="", topic=""):
    app, events, failed = current_app._get_current_object(), queue.Queue(), {}

    def work(kind, label, fn, agent=None, done=None):
        started = time.perf_counter()
        base = {"type": "step", "id": kind, "agent": agent or kind, "label": label}
        events.put({**base, "status": "running"})
        result, error = None, None
        with app.app_context():
            try:
                result = fn()
            except ai.AIUnavailable as e:
                error, failed[kind] = str(e), e
            except Exception:
                app.logger.exception("Course step failed: %s", kind)
                error = "This part didn't work."
        ms = round((time.perf_counter() - started) * 1000)
        events.put({**base, "status": "error" if error else "done", "ms": ms, "detail": error or done})
        return result

    def follow(jobs):
        while not all(j.done() for j in jobs):
            while not events.empty():
                yield events.get()
            time.sleep(0.05)
        while not events.empty():
            yield events.get()

    def stopped(kind):
        reason = failed.get(kind)
        later = "Please try again in a moment." if topic else "Your document is saved, so you can make the course later."
        return {"type": "error", "code": getattr(reason, "code", "ai_error"),
                "error": f"{reason or 'The course could not be created.'} {later}"}

    def read_all(pieces):
        def read(piece):
            with app.app_context():
                return study.read_part(user_id, piece)
        with ThreadPoolExecutor(5) as readers:
            return "\n\n".join(readers.map(read, pieces))

    with ThreadPoolExecutor(3) as pool:
        pieces, source = parts(text), text
        if len(pieces) > 1:
            job = pool.submit(work, "reading", "Reading the whole document", lambda: read_all(pieces), "documents", f"Read in {len(pieces)} parts")
            yield from follow([job])
            source = job.result()
            if not source:
                yield stopped("reading")
                return

        about = topic or "the material below"
        job = pool.submit(work, "notes", "Writing study notes", lambda: study.write_notes(user_id, about, source))
        yield from follow([job])
        if not job.result():
            yield stopped("notes")
            return
        notes, origin = job.result()
        title, topics = notes.title[:200], notes.topics[:8]
        general = origin is not True  # None: no document at all; False: the documents don't cover this topic
        if general:
            source = notes.markdown
        db.session.add(Note(title=title, content=notes.markdown, workspace_id=workspace_id))
        db.session.commit()

        plan = [(t, "medium", 1) for t in topics]
        jobs = [
            pool.submit(work, "flashcards", "Making flashcards", lambda: study.write_cards(user_id, title, topics, source)),
            pool.submit(work, "mindmap", "Drawing the mind map", lambda: study.write_map(user_id, title, source)),
            pool.submit(work, "quiz", "Writing the first quiz", lambda: study.write_questions(user_id, workspace_id, title, plan, source)),
        ]
        yield from follow(jobs)

    cards, tree, questions = ((j.result() or (None,))[0] for j in jobs)
    quiz = None
    if cards:
        db.session.add(Deck(title=title, cards=cards, workspace_id=workspace_id))
    if tree:
        db.session.add(MindMap(title=title, tree=tree, workspace_id=workspace_id))
    if questions:
        for i, q in enumerate(questions):
            q.position = i
        quiz = Quiz(title=title, workspace_id=workspace_id, questions=questions)
        db.session.add(quiz)
    db.session.commit()
    yield {"type": "done", "title": title, "topics": topics, "quiz_id": quiz.id if quiz else None, "general": general}
