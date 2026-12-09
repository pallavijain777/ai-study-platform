"""Turns one document into a short course: notes first, then flashcards, mind map and quiz at the same time."""
import queue
import time
from concurrent.futures import ThreadPoolExecutor

from flask import current_app

from agent_learn_api import db
from agent_learn_api.models import Deck, MindMap, Note, Quiz
from agent_learn_api.utils import ai, study
from agent_learn_api.utils.documents import sample


def build(user_id, workspace_id, text):
    app, events, source = current_app._get_current_object(), queue.Queue(), sample(text)

    def work(kind, label, fn):
        started = time.perf_counter()
        base = {"type": "step", "id": kind, "agent": kind, "label": label}
        events.put({**base, "status": "running"})
        result, error = None, None
        with app.app_context():
            try:
                result = fn()
            except ai.AIUnavailable as e:
                error = str(e)
            except Exception:
                app.logger.exception("Course step failed: %s", kind)
                error = "This part didn't work."
        ms = round((time.perf_counter() - started) * 1000)
        events.put({**base, "status": "error" if error else "done", "ms": ms, "detail": error})
        return result

    def follow(jobs):
        while not all(j.done() for j in jobs):
            while not events.empty():
                yield events.get()
            time.sleep(0.05)
        while not events.empty():
            yield events.get()

    with ThreadPoolExecutor(3) as pool:
        job = pool.submit(work, "notes", "Writing study notes", lambda: study.write_notes(user_id, "the material below", source))
        yield from follow([job])
        notes = job.result()
        if not notes:
            yield {"type": "error", "error": "The course couldn't be created. Your document is saved, so you can try again."}
            return
        title, topics = notes.title[:200], notes.topics[:6]
        db.session.add(Note(title=title, content=notes.markdown, workspace_id=workspace_id))
        db.session.commit()

        plan = [(t, "medium", 1) for t in topics]
        jobs = [
            pool.submit(work, "flashcards", "Making flashcards", lambda: study.write_cards(user_id, title, topics, source)),
            pool.submit(work, "mindmap", "Drawing the mind map", lambda: study.write_map(user_id, title, source)),
            pool.submit(work, "quiz", "Writing the first quiz", lambda: study.write_questions(user_id, workspace_id, title, plan, source)),
        ]
        yield from follow(jobs)

    cards, tree, questions = (j.result() for j in jobs)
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
    yield {"type": "done", "title": title, "topics": topics, "quiz_id": quiz.id if quiz else None}
