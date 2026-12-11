from datetime import datetime, timezone

from agent_learn_api import db

MAX_CHARS = 250_000  # the most text kept from one document


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def iso(value):
    return value.isoformat() + "Z" if value else None


def _children(model, **kw):
    return db.relationship(model, cascade="all, delete-orphan", lazy="select", **kw)


def _workspace_fk():
    return db.Column(db.Integer, db.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200))
    is_verified = db.Column(db.Boolean, nullable=False, default=False)
    is_guest = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    workspaces = _children("Workspace")

    def as_dict(self):
        return {"id": self.id, "name": self.name, "email": None if self.is_guest else self.email, "is_guest": self.is_guest}


class VerificationCode(db.Model):
    __tablename__ = "verification_codes"
    email = db.Column(db.String(120), primary_key=True)
    code = db.Column(db.String(10), nullable=False)
    attempts = db.Column(db.Integer, nullable=False, default=0)
    expires_at = db.Column(db.DateTime, nullable=False)


class AIUsage(db.Model):
    """One row per AI call. Not linked to users, so the daily total survives guest clean-up."""
    __tablename__ = "ai_usage"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=False, index=True)
    kind = db.Column(db.String(30), nullable=False)
    input_tokens = db.Column(db.Integer, nullable=False)
    output_tokens = db.Column(db.Integer, nullable=False)
    cost_usd = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)


class Workspace(db.Model):
    __tablename__ = "workspaces"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    is_sample = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    messages = _children("Chat", order_by="Chat.id")
    documents = _children("Document", order_by="Document.id.desc()")
    notes = _children("Note", order_by="Note.id.desc()")
    decks = _children("Deck", order_by="Deck.id.desc()")
    mindmaps = _children("MindMap", order_by="MindMap.id.desc()")
    quizzes = _children("Quiz", order_by="Quiz.id.desc()")
    questions = _children("Question", order_by="Question.id")


class Chat(db.Model):
    __tablename__ = "chat_messages"
    id = db.Column(db.Integer, primary_key=True)
    role = db.Column(db.String(20), nullable=False)
    content = db.Column(db.Text, nullable=False)
    trace = db.Column(db.JSON)  # the agent steps shown in the live view
    sources = db.Column(db.JSON)
    artifact = db.Column(db.JSON)  # quiz, mind map or notes the agent created
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    workspace_id = _workspace_fk()

    def as_dict(self):
        return {"id": self.id, "role": self.role, "content": self.content, "trace": self.trace or [],
                "sources": self.sources or [], "artifact": self.artifact, "created_at": iso(self.created_at)}


class Document(db.Model):
    __tablename__ = "documents"
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    mime = db.Column(db.String(120), nullable=False)
    data = db.deferred(db.Column(db.LargeBinary, nullable=False))
    text = db.deferred(db.Column(db.Text, nullable=False))
    chars = db.Column(db.Integer, nullable=False)
    uploaded_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    workspace_id = _workspace_fk()
    chunks = _children("Chunk", order_by="Chunk.id")

    def as_dict(self):
        return {"id": self.id, "filename": self.filename, "chars": self.chars, "complete": self.chars < MAX_CHARS,
                "uploaded_at": iso(self.uploaded_at)}


class Chunk(db.Model):
    __tablename__ = "chunks"
    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.Text, nullable=False)
    document_id = db.Column(db.Integer, db.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)


class Note(db.Model):
    __tablename__ = "notes"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    workspace_id = _workspace_fk()

    def as_dict(self):
        return {"id": self.id, "title": self.title, "content": self.content, "created_at": iso(self.created_at)}


class Deck(db.Model):
    __tablename__ = "decks"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    cards = db.Column(db.JSON, nullable=False)  # [{front, back, topic}]
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    workspace_id = _workspace_fk()

    def as_dict(self):
        return {"id": self.id, "title": self.title, "cards": self.cards, "created_at": iso(self.created_at)}


class MindMap(db.Model):
    __tablename__ = "mindmaps"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    tree = db.Column(db.JSON, nullable=False)  # {label, children: [...]}
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    workspace_id = _workspace_fk()

    def as_dict(self):
        return {"id": self.id, "title": self.title, "tree": self.tree, "created_at": iso(self.created_at)}


class Quiz(db.Model):
    __tablename__ = "quizzes"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    adaptive = db.Column(db.Boolean, nullable=False, default=False)
    focus = db.Column(db.JSON)  # weak topics this quiz targets
    score = db.Column(db.Integer)  # percent, set on submit
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    submitted_at = db.Column(db.DateTime)
    workspace_id = _workspace_fk()
    questions = db.relationship("Question", order_by="Question.position", cascade="all, delete-orphan", overlaps="questions")

    def as_dict(self, full=False):
        out = {"id": self.id, "title": self.title, "adaptive": self.adaptive, "focus": self.focus or [],
               "score": self.score, "count": len(self.questions), "workspace_id": self.workspace_id,
               "created_at": iso(self.created_at), "submitted_at": iso(self.submitted_at)}
        if full:
            out["questions"] = [q.as_dict(reveal=self.submitted_at is not None) for q in self.questions]
        return out


class Question(db.Model):
    """A question with no quiz_id sits in the workspace's bank until an adaptive quiz picks it."""
    __tablename__ = "questions"
    id = db.Column(db.Integer, primary_key=True)
    type = db.Column(db.String(10), nullable=False)  # mcq | short
    topic = db.Column(db.String(120), nullable=False)
    difficulty = db.Column(db.String(10), nullable=False, default="medium")
    text = db.Column(db.Text, nullable=False)
    options = db.Column(db.JSON)
    answer = db.Column(db.Text, nullable=False)
    explanation = db.Column(db.Text, nullable=False)
    position = db.Column(db.Integer, nullable=False, default=0)
    given_answer = db.Column(db.Text)
    is_correct = db.Column(db.Boolean)
    answered_at = db.Column(db.DateTime)
    quiz_id = db.Column(db.Integer, db.ForeignKey("quizzes.id", ondelete="CASCADE"), index=True)
    workspace_id = _workspace_fk()

    def as_dict(self, reveal):
        out = {"id": self.id, "type": self.type, "topic": self.topic, "difficulty": self.difficulty,
               "text": self.text, "options": self.options}
        if reveal:  # answers never leave the server before the quiz is submitted
            out |= {"answer": self.answer, "explanation": self.explanation,
                    "given_answer": self.given_answer, "is_correct": self.is_correct}
        return out

    def copy(self):
        return Question(type=self.type, topic=self.topic, difficulty=self.difficulty, text=self.text,
                        options=self.options, answer=self.answer, explanation=self.explanation,
                        workspace_id=self.workspace_id)
