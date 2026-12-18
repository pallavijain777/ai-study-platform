import io
import json
import threading

import pytest
from werkzeug.serving import make_server

from agent_learn_api import create_app, db
from agent_learn_api.models import AIUsage, Question, User
from agent_learn_api.routes import common
from agent_learn_api.samples import COURSES
from agent_learn_api.utils import ai
from agent_learn_api.utils.documents import PART, make_chunks, material, parts, search
from tests import fake_anthropic


@pytest.fixture(scope="session")
def fake_url():
    server = make_server("127.0.0.1", 0, fake_anthropic.app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}"


@pytest.fixture
def make(tmp_path, fake_url):
    def _make(ai=True, **extra):
        common._hits.clear()
        fake_anthropic.state.update(delay=0, fail=False, refuse=False, requests=[])
        return create_app({"SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 't.db').as_posix()}", "SECRET_KEY": "x" * 40, "MAIL_USERNAME": None,
                           "ANTHROPIC_API_KEY": "test" if ai else None, "ANTHROPIC_BASE_URL": fake_url, "AI_MODEL": "claude-sonnet-5-5", "SERPER_API_KEY": None, "DAILY_AI_BUDGET_USD": 1.0, **extra})
    return _make


class Client:
    def __init__(self, app):
        self.c, self.h = app.test_client(), {}

    def __call__(self, method, path, body=None, **kw):
        return self.c.open("/api" + path, method=method, json=body, headers=self.h, **kw)

    def lines(self, path, body=None):
        return [json.loads(x) for x in self("POST", path, body).get_data(as_text=True).splitlines()]

    def demo(self, course="Cell Biology"):
        self.h = {"Authorization": "Bearer " + self("POST", "/auth/demo").json["token"]}
        self.wid = next(w["id"] for w in self("GET", "/workspaces/").json if w["name"] == course)
        return self


def test_demo_works_without_ai(make):
    c = Client(make(ai=False)).demo()
    p = c("GET", f"/workspaces/{c.wid}/progress").json
    assert [s["score"] for s in p["scores"]] == [40, 60, 80]
    assert {t["topic"]: t["percent"] for t in p["topics"]} == {
        "Cellular respiration": 0, "Cell division": 33, "Photosynthesis": 67, "Cell structure": 100, "Genetics": 100}
    quiz = c("POST", f"/workspaces/{c.wid}/quizzes", {"adaptive": True}).json
    assert quiz["focus"] == ["Cellular respiration", "Cell division", "Photosynthesis"]
    assert [q["topic"] for q in quiz["questions"]].count("Cellular respiration") == 3
    assert not any(k in quiz["questions"][0] for k in ("answer", "explanation", "is_correct"))
    assert c("GET", f"/workspaces/{c.wid}/chat").json == []
    assert c.lines(f"/workspaces/{c.wid}/chat", {"message": "hi"})[-1]["code"] == "ai_off"


def test_training_sample_works_without_ai(make):
    c = Client(make(ai=False)).demo("Security Onboarding")
    p = c("GET", f"/workspaces/{c.wid}/progress").json
    assert [s["score"] for s in p["scores"]] == [60, 40, 80]
    assert {t["topic"]: t["percent"] for t in p["topics"]} == {
        "Handling data": 0, "Reporting incidents": 33, "Phishing": 67, "Devices and travel": 100, "Passwords and sign-in": 100}
    assert c("POST", f"/workspaces/{c.wid}/quizzes", {"adaptive": True}).json["focus"] == ["Handling data", "Reporting incidents", "Phishing"]
    doc = c("GET", f"/workspaces/{c.wid}/documents").json[0]
    assert c("GET", f"/documents/{doc['id']}/file").data.startswith(b"%PDF")


@pytest.mark.parametrize("course", COURSES.values(), ids=COURSES)
def test_sample_content_is_consistent(course):
    rows = [row for *_, rows in course.QUIZZES for row in rows] + course.BANK
    topics = {row[0] for row in rows}
    assert len({row[2] for row in rows}) == len(rows)  # no question appears twice
    for topic, level, text, answer, wrong, why in rows:
        assert level in ("easy", "medium", "hard") and why and len({answer, *wrong}) == 4, text
    assert {t for t, _, _ in course.CARDS} == topics == {b["label"] for b in course.MAP["children"]}
    assert all(f"## {t}\n" in course.DOCUMENT and f"## {t}\n" in course.NOTES for t in topics)


def test_sample_opens_again_after_deletion(make):
    c = Client(make(ai=False)).demo("Security Onboarding")
    assert c("POST", "/workspaces/samples/training").json["id"] == c.wid
    c("DELETE", f"/workspaces/{c.wid}")
    again = c("POST", "/workspaces/samples/training").json
    assert again["name"] == "Security Onboarding" and again["quizzes"] == 3
    assert len(c("GET", "/workspaces/").json) == 2
    assert c("POST", "/workspaces/samples/nothing").status_code == 404


def test_adaptive_never_runs_dry_without_ai(make):
    c = Client(make(ai=False)).demo()
    for _ in range(6):
        quiz = c("POST", f"/workspaces/{c.wid}/quizzes", {"adaptive": True, "focus": "Cellular respiration"})
        assert quiz.status_code == 201, quiz.json
        out = c("POST", f"/quizzes/{quiz.json['id']}/submit", {"answers": {}}).json
        assert out["score"] == 0 and out["questions"][0]["explanation"]


def test_scores_improve_mastery_and_submit_once(make):
    app = make(ai=False)
    c = Client(app).demo()
    quiz = c("POST", f"/workspaces/{c.wid}/quizzes", {"adaptive": True, "focus": "Cellular respiration"}).json
    with app.app_context():
        right = {str(q.id): q.answer for q in Question.query.filter_by(quiz_id=quiz["id"])}
    assert c("POST", f"/quizzes/{quiz['id']}/submit", {"answers": right}).json["score"] == 100
    assert c("POST", f"/quizzes/{quiz['id']}/submit", {"answers": right}).status_code == 400
    topics = {t["topic"]: t["percent"] for t in c("GET", f"/workspaces/{c.wid}/progress").json["topics"]}
    assert topics["Cellular respiration"] == 83


def test_users_cannot_reach_each_other(make):
    app = make()
    a, b, anon = Client(app).demo(), Client(app).demo(), Client(app)
    ids = {k: a("GET", f"/workspaces/{a.wid}/{k}").json[0]["id"] for k in ("documents", "notes", "decks", "mindmaps", "quizzes")}
    paths = [("GET", f"/workspaces/{a.wid}"), ("DELETE", f"/workspaces/{a.wid}"), ("GET", f"/workspaces/{a.wid}/progress"),
             ("GET", f"/workspaces/{a.wid}/chat"), ("POST", f"/workspaces/{a.wid}/chat"), ("DELETE", f"/workspaces/{a.wid}/chat"),
             ("POST", f"/workspaces/{a.wid}/documents"), ("POST", f"/workspaces/{a.wid}/quizzes"), ("POST", f"/workspaces/{a.wid}/course"),
             ("GET", f"/documents/{ids['documents']}"), ("GET", f"/documents/{ids['documents']}/file"), ("POST", f"/documents/{ids['documents']}/course"),
             ("GET", f"/notes/{ids['notes']}/pdf"), ("GET", f"/quizzes/{ids['quizzes']}"), ("POST", f"/quizzes/{ids['quizzes']}/submit"),
             ("POST", f"/quizzes/{ids['quizzes']}/retake"), *[("DELETE", f"/{k}/{i}") for k, i in ids.items()],
             *[("GET", f"/workspaces/{a.wid}/{k}") for k in ids]]
    for method, path in paths:
        assert b(method, path, {"message": "x", "topic": "x"}).status_code == 404, path
        assert anon(method, path, {"message": "x", "topic": "x"}).status_code == 401, path


@pytest.mark.parametrize("text,agent,kind", [("What is osmosis?", "tutor", None), ("Give me a quiz", "quiz", "quiz"),
                                             ("Draw a mind map", "mindmap", "mindmap"), ("Write notes", "notes", "notes"),
                                             ("What does my document say about energy?", "documents", None)])
def test_each_agent_answers_with_a_trace(make, text, agent, kind):
    c = Client(make()).demo()
    events = c.lines(f"/workspaces/{c.wid}/chat", {"message": text})
    done = events[-1]
    assert done["type"] == "done", done
    m = done["message"]
    assert m["content"] and m["trace"][0]["detail"] == agent and m["trace"][-1]["agent"] == agent
    assert all(s["status"] == "done" and s["ms"] >= 0 for s in m["trace"])
    assert (m["artifact"] or {}).get("kind") == kind
    assert len(c("GET", f"/workspaces/{c.wid}/chat").json) == 2
    if agent == "documents":
        assert m["sources"][0]["filename"] == "cell-biology-basics.txt"


def test_old_citation_numbers_are_not_sent_again(make):
    c = Client(make()).demo()
    first = c.lines(f"/workspaces/{c.wid}/chat", {"message": "What does my document say about energy?"})[-1]["message"]
    assert "[1]" in first["content"]
    c.lines(f"/workspaces/{c.wid}/chat", {"message": "What does my document say about DNA?"})
    turns = fake_anthropic.state["requests"][-1]["messages"]
    assert [t["role"] for t in turns] == ["user", "assistant", "user"]
    assert "[1]" not in turns[1]["content"] and "[1]" in turns[2]["content"]


def test_upload_to_course(make):
    c = Client(make()).demo()
    wid = c("POST", "/workspaces/", {"name": "Whales"}).json["id"]
    up = c.c.post(f"/api/workspaces/{wid}/documents", headers=c.h, data={"file": (io.BytesIO(b"The blue whale is the largest animal. " * 60), "whales.txt")})
    assert up.status_code == 201, up.json
    events = c.lines(f"/documents/{up.json['id']}/course")
    assert events[-1]["type"] == "done" and {e["id"] for e in events if e.get("status") == "done"} == {"notes", "flashcards", "mindmap", "quiz"}
    quiz = c("GET", f"/quizzes/{events[-1]['quiz_id']}").json
    assert len(quiz["questions"]) == 3  # the question with an impossible answer was dropped
    answers = {str(q["id"]): "Right" if q["type"] == "mcq" else "a big whale, the blue one" for q in quiz["questions"]}
    assert c("POST", f"/quizzes/{quiz['id']}/submit", {"answers": answers}).json["score"] == 100
    note = c("GET", f"/workspaces/{wid}/notes").json[0]
    assert c("GET", f"/notes/{note['id']}/pdf").data.startswith(b"%PDF")
    bad = c.c.post(f"/api/workspaces/{wid}/documents", headers=c.h, data={"file": (io.BytesIO(b"<script>"), "x.html")})
    assert bad.status_code == 400
    assert c("DELETE", f"/workspaces/{wid}").status_code == 200


def test_topic_to_course(make):
    c = Client(make()).demo()
    wid = c("POST", "/workspaces/", {"name": "Whales"}).json["id"]
    events = c.lines(f"/workspaces/{wid}/course", {"topic": "Blue whales"})
    done = events[-1]
    assert done["type"] == "done" and done["general"] is True and done["quiz_id"]
    assert {e["id"] for e in events if e.get("status") == "done"} == {"notes", "flashcards", "mindmap", "quiz"}
    prompts = _prompts()
    first = next(i for i, p in enumerate(prompts) if "Write study notes on: Blue whales" in p)
    assert "<source>" not in prompts[first] and len(prompts[first + 1:]) >= 3
    assert all("Some **bold** text" in p for p in prompts[first + 1:])  # the rest follows the notes
    assert [len(c("GET", f"/workspaces/{wid}/{k}").json) for k in ("notes", "decks", "mindmaps")] == [1, 1, 1]
    assert c("POST", f"/workspaces/{wid}/course", {"topic": " "}).status_code == 400


def test_topic_course_uses_the_documents_when_they_cover_it(make):
    c = Client(make()).demo()
    wid, _ = _upload(c, POLICY)
    done = c.lines(f"/workspaces/{wid}/course", {"topic": "Annual leave"})[-1]
    assert done["type"] == "done" and done["general"] is False
    prompts = _prompts()
    assert all("receives 27 days" in p for p in prompts[next(i for i, p in enumerate(prompts) if "Write study notes on: Annual leave" in p):])


def _upload(c, text, name="policy.txt"):
    wid = c("POST", "/workspaces/", {"name": "Leave policy"}).json["id"]
    up = c.c.post(f"/api/workspaces/{wid}/documents", headers=c.h, data={"file": (io.BytesIO(text.encode()), name)})
    assert up.status_code == 201, up.json
    return wid, up.json


def _prompts():
    out = []
    for body in fake_anthropic.state["requests"]:
        last = body["messages"][-1]["content"]
        out.append(last if isinstance(last, str) else " ".join(b.get("text", "") for b in last))
    return out


POLICY = "Every full-time employee at Brightwater receives 27 days of annual leave. A doctor's note is needed from day 6 of sick leave."


@pytest.mark.parametrize("path,body", [("quizzes", {"topic": "Annual leave"}), ("notes", {"topic": "Annual leave"}),
                                       ("decks", {"topic": "Annual leave"}), ("mindmaps", {"topic": "Annual leave"})])
def test_everything_made_later_uses_the_uploaded_material(make, path, body):
    c = Client(make()).demo()
    wid, _ = _upload(c, POLICY)
    made = c("POST", f"/workspaces/{wid}/{path}", body)
    assert made.status_code == 201 and made.json["from_material"] is True
    assert "receives 27 days" in _prompts()[-1]
    assert c("POST", f"/workspaces/{wid}/{path}", {"topic": "Something unrelated"}).json["from_material"] is False
    empty = c("POST", "/workspaces/", {"name": "Empty"}).json["id"]
    assert c("POST", f"/workspaces/{empty}/{path}", body).json["from_material"] is None
    assert "<source>" not in _prompts()[-1]


def test_router_search_words_find_passages_the_question_misses(make):
    c = Client(make()).demo()
    wid, _ = _upload(c, "Zebrafish have dark stripes along their bodies. " * 20, "fish.txt")
    done = c.lines(f"/workspaces/{wid}/chat", {"message": "What is osmosis?"})[-1]  # no word in common with the file
    m = done["message"]
    assert m["trace"][1]["detail"] == "1 matching passage" and m["sources"][0]["filename"] == "fish.txt"


@pytest.mark.parametrize("text", ["Give me a quiz on leave", "Draw a mind map of leave", "Write notes on leave", "How much annual leave do I get?"])
def test_chat_agents_use_the_uploaded_material(make, text):
    c = Client(make()).demo()
    wid, _ = _upload(c, POLICY)
    done = c.lines(f"/workspaces/{wid}/chat", {"message": text})[-1]
    assert done["type"] == "done", done
    assert "receives 27 days" in _prompts()[-1]
    if done["message"]["artifact"]:
        assert "based on your material" in done["message"]["content"]


def test_adaptive_quiz_uses_the_uploaded_material(make):
    c = Client(make()).demo()
    wid, _ = _upload(c, POLICY)
    quiz = c("POST", f"/workspaces/{wid}/quizzes", {"topic": "Annual leave"}).json
    c("POST", f"/quizzes/{quiz['id']}/submit", {"answers": {}})
    assert c("POST", f"/workspaces/{wid}/quizzes", {"adaptive": True}).status_code == 201
    assert "receives 27 days" in _prompts()[-1] and "Don't repeat these questions" in _prompts()[-1]


def test_long_document_is_read_to_the_end(make):
    app = make()
    c = Client(app).demo()
    pages = [f"MARK{i:03d} " + "General text about the workplace and its rules. " * 40 for i in range(60)]  # about 115,000 characters
    wid, doc = _upload(c, "\n\n".join([*pages, "The emergency assembly point is the Larkspur car park."]), "handbook.txt")
    assert doc["complete"]
    events = c.lines(f"/documents/{doc['id']}/course")
    assert events[-1]["type"] == "done", events[-1]
    assert {e["id"] for e in events if e.get("status") == "done"} == {"reading", "notes", "flashcards", "mindmap", "quiz"}
    read = [p for p in _prompts() if "this part of a longer document" in p]
    assert len(read) > 4 and all(sum(f"MARK{i:03d}" in p for p in read) == 1 for i in range(60))
    assert any("Larkspur" in p for p in read)
    notes = next(p for p in _prompts() if p.startswith("Write study notes"))
    assert notes.count("- Condensed") == len(read)
    with app.app_context():  # a later quiz gets the right passage, not the whole file
        found = material(wid, ["emergency assembly point"])
        assert "Larkspur" in found and len(found) <= PART + 2000
        assert len(material(wid, ["zzz"])) <= PART + 2000


def test_parts_lose_nothing(make):
    text = " ".join(f"word{i}" for i in range(20_000))
    assert " ".join(p.strip() for p in parts(text)).split() == text.split()
    assert all(len(p) <= PART for p in parts(text)) and parts("short") == ["short"] and parts("x" * (PART * 2 + 5))[2] == "x" * 5


def test_very_long_document_is_flagged(make):
    _, doc = _upload(Client(make(ai=False)).demo(), "word " * 60_000)
    assert doc["complete"] is False


def test_failed_course_says_why(make):
    c = Client(make(GUEST_DAILY_AI_CALLS=0)).demo()
    _, doc = _upload(c, POLICY)
    last = c.lines(f"/documents/{doc['id']}/course")[-1]
    assert last["type"] == "error" and last["code"] == "user_limit" and "AI limit" in last["error"] and "is saved" in last["error"]


def test_calls_wait_for_reserved_money_instead_of_failing(make, monkeypatch):
    """Two visitors at once, with room to reserve only one call at a time: both must still get an answer."""
    app = make(DAILY_AI_BUDGET_USD=0.09)  # notes reserve about 0.08
    fake_anthropic.state["delay"] = 0.5
    clients, out = [Client(app).demo() for _ in range(2)], []
    threads = [threading.Thread(target=lambda c=c: out.append(c("POST", f"/workspaces/{c.wid}/notes", {"topic": "Cells"}))) for c in clients]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert [r.status_code for r in out] == [201, 201], [r.json for r in out]
    assert ai._reserved["usd"] == pytest.approx(0)
    monkeypatch.setattr(ai, "WAIT_SECONDS", 0)
    monkeypatch.setitem(ai._reserved, "usd", 0.05)
    assert clients[0]("POST", f"/workspaces/{clients[0].wid}/notes", {"topic": "Cells"}).json["code"] == "busy"


def test_spending_limits(make):
    app = make(DAILY_AI_BUDGET_USD=0.0001)
    c = Client(app).demo()
    assert c.lines(f"/workspaces/{c.wid}/chat", {"message": "hi"})[-1]["code"] == "budget"
    app = make(GUEST_DAILY_AI_CALLS=2)
    c = Client(app).demo()
    assert c.lines(f"/workspaces/{c.wid}/chat", {"message": "hi"})[-1]["type"] == "done"
    assert c.lines(f"/workspaces/{c.wid}/chat", {"message": "hi"})[-1]["code"] == "user_limit"
    with app.app_context():
        assert AIUsage.query.count() == 2 and AIUsage.query.first().cost_usd > 0


def test_ai_failure_is_reported_and_nothing_half_saved(make):
    c = Client(make()).demo()
    fake_anthropic.state["fail"] = True
    assert c.lines(f"/workspaces/{c.wid}/chat", {"message": "hi"})[-1]["code"] == "ai_error"
    assert c("GET", f"/workspaces/{c.wid}/chat").json == []


def test_accounts(make):
    app = make()
    c = Client(app)
    me = {"name": "Asha", "email": "asha@example.com", "password": "long-enough"}
    assert c("POST", "/auth/signup", {**me, "password": "short"}).status_code == 400
    assert c("POST", "/auth/signup", me).status_code == 201
    assert c("POST", "/auth/signup", me).status_code == 400
    assert c("POST", "/auth/login", {**me, "password": "wrong-one"}).status_code == 400
    assert c("POST", "/auth/login", me).json["user"]["name"] == "Asha"

    app = make(MAIL_USERNAME="noreply@example.com")
    from agent_learn_api import mail
    app.extensions["mail"].suppress = True
    c = Client(app)
    with app.app_context(), mail.record_messages() as sent:
        assert c("POST", "/auth/signup", {**me, "email": "b@example.com"}).json == {"verify": True}
        code = sent[0].body.split("code is ")[1][:6]
    assert c("POST", "/auth/login", {**me, "email": "b@example.com"}).status_code == 400
    assert c("POST", "/auth/verify", {"email": "b@example.com", "code": "nope"}).status_code == 400
    assert c("POST", "/auth/verify", {"email": "b@example.com", "code": code}).status_code == 201


def test_old_guests_are_removed(make):
    from datetime import timedelta
    app = make()
    Client(app).demo()
    with app.app_context():
        User.query.first().created_at -= timedelta(days=3)
        db.session.commit()
    Client(app).demo()
    with app.app_context():
        assert User.query.count() == 1


def test_requests_follow_the_current_api(make):
    c = Client(make()).demo()
    assert c.lines(f"/workspaces/{c.wid}/chat", {"message": "What is osmosis?"})[-1]["type"] == "done"
    router, tutor = fake_anthropic.state["requests"]
    assert router["model"] == "claude-sonnet-5-5" and router["output_config"]["effort"] == "low"
    assert router["output_config"]["format"]["type"] == "json_schema" and router["max_tokens"] > 2000
    assert tutor["stream"] and tutor["output_config"] == {"effort": "medium"} and tutor["fallbacks"] == "default"
    assert tutor["system"].startswith("You are a patient") and tutor["messages"][-1] == {"role": "user", "content": "What is osmosis?"}
    for body in (router, tutor):  # removed or rejected on current models
        assert not {"temperature", "top_p", "top_k", "thinking"} & set(body)
    c2 = Client(make(AI_MODEL="claude-haiku-5-5")).demo()
    c2.lines(f"/workspaces/{c2.wid}/chat", {"message": "What is osmosis?"})
    assert "fallbacks" not in fake_anthropic.state["requests"][-1]  # this model has no server-side fallback


def test_refusal_is_reported(make):
    c = Client(make()).demo()
    fake_anthropic.state["refuse"] = True
    assert c.lines(f"/workspaces/{c.wid}/chat", {"message": "hi"})[-1]["code"] == "refused"
    assert c("GET", f"/workspaces/{c.wid}/chat").json == []


def test_photo_of_a_page_is_read(make):
    c = Client(make()).demo()
    up = c.c.post(f"/api/workspaces/{c.wid}/documents", headers=c.h, data={"file": (io.BytesIO(b"fake png"), "page.png")})
    assert up.status_code == 201, up.json
    image = fake_anthropic.state["requests"][-1]["messages"][0]["content"][0]
    assert image["type"] == "image" and image["source"]["media_type"] == "image/png"


def test_search_ranks_the_relevant_passage_first(make):
    app = make(ai=False)
    c = Client(app).demo()
    with app.app_context():
        texts = ["Plants make glucose by photosynthesis in chloroplasts. " * 3, "Mitochondria release energy from glucose in cells. " * 3,
                 "The French Revolution began in 1789. " * 3]
        doc = db.session.get(__import__("agent_learn_api.models", fromlist=["Document"]).Document,
                             c("GET", f"/workspaces/{c.wid}/documents").json[0]["id"])
        for t in texts:
            doc.chunks.extend(make_chunks(t))
        db.session.commit()
        found = search(c.wid, "Where do cells release energy?")
        assert "Mitochondria" in found[0]["text"]
        assert not any("1789" in f["text"] for f in found)
        assert search(c.wid, "the and of") == []
