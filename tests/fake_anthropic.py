"""A small stand-in for the Anthropic Messages API, so the real SDK code can be tested without a key or any cost.
Run on its own for manual checks: python tests/fake_anthropic.py  (then set ANTHROPIC_BASE_URL=http://127.0.0.1:5099)"""
import json
import time

from flask import Flask, Response, jsonify, request

app = Flask(__name__)
state = {"delay": 0.0, "fail": False, "refuse": False, "requests": []}
USAGE = {"input_tokens": 100, "output_tokens": 50}


def q(i, topic, kind="mcq"):
    return {"type": kind, "topic": topic, "difficulty": "easy", "text": f"Test question {i} {time.time_ns()}", "explanation": "Because.",
            "options": ["Right", "Wrong 1", "Wrong 2", "Wrong 3"] if kind == "mcq" else [], "answer": "Right" if kind == "mcq" else "Blue whale"}


def reply(fields, prompt):
    """Picks the answer by the fields the requested schema has."""
    origin = {"from_material": "unrelated" not in prompt.split("<source>")[0].lower()}
    if "facts" in fields:
        return {"facts": [f"Condensed {prompt.split('MARK')[1][:3] if 'MARK' in prompt else 'part'}"]}
    if "agent" in fields:
        text = prompt.split("Message:")[-1].lower()
        agent = next((a for a, w in (("quiz", "quiz"), ("mindmap", "mind map"), ("notes", "notes"), ("documents", "document")) if w in text), "tutor")
        return {"agent": agent, "topic": "Test topic", **({"search": "zebrafish stripes"} if "search" in fields else {})}
    if "markdown" in fields:
        return {**origin, "title": "Test course", "topics": ["Alpha", "Beta", "Gamma", "Delta"], "markdown": "## Alpha\nSome **bold** text → arrow.\n\n- One\n- Two"}
    if "cards" in fields:
        return {**origin, "cards": [{"front": f"Front {i}", "back": f"Back {i}", "topic": "Alpha"} for i in range(4)]}
    if "questions" in fields:
        bad = {**q(9, "Alpha"), "answer": "Not an option"}
        return {**origin, "questions": [q(1, "Alpha"), q(2, "Beta"), bad, q(3, "Gamma", "short"), q(4, "Delta")]}
    if "verdicts" in fields:
        return {"verdicts": [{"number": 1, "correct": "whale" in prompt.split("<student_answer>")[-1].lower()}]}
    if "label" in fields:
        return {**origin, "label": "Test map", "children": [{"label": "Alpha", "children": [{"label": "One", "children": [{"label": "Deep"}]}]},
                                                  {"label": "Beta", "children": []}]}


def message(body, content, stop="end_turn"):
    return {"id": "msg_test", "type": "message", "role": "assistant", "model": body["model"], "content": content,
            "stop_reason": stop, "stop_sequence": None, "usage": USAGE}


def event(kind, **data):
    return f"event: {kind}\ndata: {json.dumps({'type': kind, **data})}\n\n"


@app.post("/v1/messages")
def messages():
    time.sleep(state["delay"])
    body = request.json
    state["requests"].append(body)
    if state["fail"]:
        return jsonify(type="error", error={"type": "invalid_request_error", "message": "boom"}), 400
    last = body["messages"][-1]["content"]
    prompt = last if isinstance(last, str) else " ".join(b.get("text", "") for b in last)
    fmt = body.get("output_config", {}).get("format")

    if not body.get("stream"):
        if state["refuse"]:
            return jsonify(message(body, [], "refusal"))
        text = json.dumps(reply(set(fmt["schema"]["properties"]), prompt)) if fmt else "Text read from the image: the mitochondria is the powerhouse of the cell."
        return jsonify(message(body, [{"type": "text", "text": text}]))

    def parts():
        yield event("message_start", message={**message(body, [], None), "usage": {"input_tokens": 100, "output_tokens": 1}})
        yield event("content_block_start", index=0, content_block={"type": "text", "text": ""})
        text = "This is a **simulated** answer used for testing. " + ("It cites your material [1]." if "<sources>" in prompt else "No real AI was called.")
        for word in text.split(" "):
            time.sleep(state["delay"] / 10)
            yield event("content_block_delta", index=0, delta={"type": "text_delta", "text": word + " "})
        yield event("content_block_stop", index=0)
        stop = "refusal" if state["refuse"] else "end_turn"
        yield event("message_delta", delta={"stop_reason": stop, "stop_sequence": None}, usage={"output_tokens": 50})
        yield event("message_stop")

    return Response(parts(), mimetype="text/event-stream")


if __name__ == "__main__":
    state["delay"] = 0.8
    app.run(port=5099, threaded=True)
