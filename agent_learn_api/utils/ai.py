"""The only place that calls Claude. Every call is checked against the daily limits and its cost is recorded."""
import base64
import threading
import time
from contextlib import contextmanager

import anthropic
from flask import current_app
from sqlalchemy import func, insert, select

from agent_learn_api import db
from agent_learn_api.models import AIUsage, User, utcnow

# USD per million input and output tokens. AI_PRICE_INPUT / AI_PRICE_OUTPUT override these.
PRICES = {
    "claude-opus-5-5": (4.0, 20.0),
    "claude-sonnet-5-5": (2.0, 10.0),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-fable-5-2": (8.0, 40.0),
}
# If a safety check declines a request on these models, the API retries it on a suitable model in the same call.
FALLBACK_MODELS = {"claude-opus-5-5", "claude-sonnet-5-5", "claude-fable-5-2"}
# Thinking is always on, so each call needs room for it on top of the reply. Quick decisions think less.
EFFORT = {"router": "low", "grading": "low", "reading": "low"}
THINKING_ROOM = {"low": 2000, "medium": 4000}
WAIT_SECONDS = 20  # how long a call waits for money that other running calls have reserved

_room = threading.Condition()
_reserved = {"usd": 0.0}
_clients = {}


class AIUnavailable(Exception):
    def __init__(self, message, code="ai_unavailable"):
        super().__init__(message)
        self.code = code


def enabled() -> bool:
    return bool(current_app.config["ANTHROPIC_API_KEY"])


def _tokens(text) -> int:
    return len(str(text)) // 3 + 50  # deliberately a little high


def _prices():
    cfg = current_app.config
    # An unlisted model is costed like the most expensive one, so the spending cap stays safe
    listed = PRICES.get(cfg["AI_MODEL"], max(PRICES.values()))
    return cfg["AI_PRICE_INPUT"] or listed[0], cfg["AI_PRICE_OUTPUT"] or listed[1]


def _client():
    cfg = current_app.config
    key = (cfg["ANTHROPIC_API_KEY"], cfg["ANTHROPIC_BASE_URL"])
    if key not in _clients:
        _clients[key] = anthropic.Anthropic(api_key=key[0], base_url=key[1], timeout=180, max_retries=2)
    return _clients[key]


@contextmanager
def _metered(user_id: int, kind: str, input_tokens: int, max_output: int):
    """Reserve the worst-case cost, run the call, then record what it really used."""
    cfg = current_app.config
    if not enabled():
        raise AIUnavailable("Live AI isn't switched on for this site yet. The sample courses, quizzes and progress still work.", "ai_off")
    price_in, price_out = _prices()
    worst = (input_tokens * price_in + max_output * price_out) / 1e6
    start = utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    deadline = time.monotonic() + WAIT_SECONDS
    with _room:
        while True:
            with db.engine.connect() as c:
                spent = c.execute(select(func.coalesce(func.sum(AIUsage.cost_usd), 0.0)).where(AIUsage.created_at >= start)).scalar()
                calls = c.execute(select(func.count()).select_from(AIUsage).where(AIUsage.user_id == user_id, AIUsage.created_at >= start)).scalar()
                guest = c.execute(select(User.is_guest).where(User.id == user_id)).scalar()
            if calls >= (cfg["GUEST_DAILY_AI_CALLS"] if guest else cfg["USER_DAILY_AI_CALLS"]):
                hint = " Create a free account for a higher limit." if guest else ""
                raise AIUnavailable(f"You've reached today's AI limit.{hint}", "user_limit")
            if spent + worst > cfg["DAILY_AI_BUDGET_USD"]:
                raise AIUnavailable("Today's AI budget for this demo is used up. It resets at midnight UTC.", "budget")
            if spent + _reserved["usd"] + worst <= cfg["DAILY_AI_BUDGET_USD"]:
                break
            # The rest is only held by calls still running, and most of it comes back when they finish
            left = deadline - time.monotonic()
            if left <= 0:
                raise AIUnavailable("The demo is busy right now. Please try again in a minute.", "busy")
            _room.wait(left)
        _reserved["usd"] += worst
    # Until the real numbers arrive, assume the worst, so a call that breaks off is not under-counted
    usage = {"input": input_tokens, "output": max_output}
    try:
        yield usage
    except AIUnavailable:
        raise
    except Exception as e:
        current_app.logger.exception("AI call failed: %s", kind)
        raise AIUnavailable("The AI service didn't respond properly. Please try again.", "ai_error") from e
    finally:
        cost = (usage["input"] * price_in + usage["output"] * price_out) / 1e6
        with _room:
            _reserved["usd"] -= worst
            _room.notify_all()
            with db.engine.begin() as c:
                c.execute(insert(AIUsage).values(user_id=user_id, kind=kind, input_tokens=usage["input"],
                                                 output_tokens=usage["output"], cost_usd=cost, created_at=utcnow()))


def _request(kind, max_tokens, **params):
    """Settings shared by every call. max_tokens is the size of the reply; room for thinking is added here."""
    cfg = current_app.config
    effort = EFFORT.get(kind, "medium")
    extra = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"} if cfg["AI_MODEL"] in FALLBACK_MODELS else {}
    return {"model": cfg["AI_MODEL"], "max_tokens": max_tokens + THINKING_ROOM[effort], "output_config": {"effort": effort}, **params, **extra}


def _finish(message, usage):
    """Record what the call used, counting every model that ran if a fallback took over."""
    runs = getattr(message.usage, "iterations", None) or [message.usage]
    usage["input"] = sum(getattr(r, "input_tokens", 0) or 0 for r in runs)
    usage["output"] = sum(getattr(r, "output_tokens", 0) or 0 for r in runs)
    if message.stop_reason == "refusal":
        raise AIUnavailable("The AI declined this request. Please rephrase it and try again.", "refused")


def _split(messages):
    """(role, text) pairs to Claude's format: one system prompt, then alternating user and assistant turns."""
    system, turns = [], []
    for role, text in messages:
        if role == "system":
            system.append(text)
            continue
        role = "user" if role in ("human", "user") else "assistant"
        if turns and turns[-1]["role"] == role:
            turns[-1]["content"] += "\n\n" + text
        else:
            turns.append({"role": role, "content": text})
    if turns and turns[0]["role"] == "assistant":
        turns.insert(0, {"role": "user", "content": "(Earlier in our conversation)"})
    return "\n\n".join(system), turns


def structured(user_id, kind, schema, system, prompt, max_tokens=3000):
    """Ask for an answer that must match a Pydantic schema."""
    params = _request(kind, max_tokens, system=system, messages=[{"role": "user", "content": prompt}])
    with _metered(user_id, kind, _tokens(system + prompt), params["max_tokens"]) as usage:
        message = _client().beta.messages.parse(output_format=schema, **params)
        _finish(message, usage)
        if message.parsed_output is None:
            raise ValueError(f"Unreadable AI output (stopped because: {message.stop_reason})")
        return message.parsed_output


def stream_text(user_id, kind, messages, max_tokens=1200):
    system, turns = _split(messages)
    params = _request(kind, max_tokens, system=system, messages=turns)
    with _metered(user_id, kind, _tokens(messages), params["max_tokens"]) as usage:
        with _client().beta.messages.stream(**params) as stream:
            yield from stream.text_stream
            _finish(stream.get_final_message(), usage)


def read_image(user_id, data: bytes, mime: str) -> str:
    image = {"type": "image", "source": {"type": "base64", "media_type": mime, "data": base64.standard_b64encode(data).decode()}}
    content = [image, {"type": "text", "text": "Write out all visible text. Then describe any diagrams in plain words."}]
    params = _request("image", 1500, messages=[{"role": "user", "content": content}])
    with _metered(user_id, "image", 5000, params["max_tokens"]) as usage:
        message = _client().beta.messages.create(**params)
        _finish(message, usage)
        return "".join(b.text for b in message.content if b.type == "text")
