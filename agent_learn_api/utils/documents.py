"""Reading uploaded files, and finding the passages that answer a question."""
import io
import math
import re
from collections import Counter
from pathlib import Path

import docx2txt
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from agent_learn_api.models import MAX_CHARS, Chunk, Document
from agent_learn_api.utils import ai

MIMES = {".pdf": "application/pdf", ".txt": "text/plain", ".md": "text/plain",
         ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
         ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
MAX_PAGES = 500
PART = 24_000  # characters given to one AI call, about 10 pages


class UnreadableFile(Exception):
    pass


def read_file(user_id, filename, data):
    ext = Path(filename).suffix.lower()
    if ext not in MIMES:
        raise UnreadableFile("Use a PDF, Word (.docx), text or image (PNG, JPG) file.")
    try:
        if ext == ".pdf":
            pages = PdfReader(io.BytesIO(data)).pages
            if len(pages) > MAX_PAGES:
                raise UnreadableFile(f"This PDF has {len(pages)} pages. The limit is {MAX_PAGES}, so please split it.")
            found, size = [], 0
            for page in pages:
                found.append(page.extract_text() or "")
                size += len(found[-1])
                if size > MAX_CHARS * 1.2:  # enough to fill the limit after tidying up
                    break
            text = "\n\n".join(found)
        elif ext == ".docx":
            text = docx2txt.process(io.BytesIO(data))
        elif ext in (".txt", ".md"):
            text = data.decode("utf-8", errors="replace")
        else:
            text = ai.read_image(user_id, data, MIMES[ext])
    except (ai.AIUnavailable, UnreadableFile):
        raise
    except Exception as e:
        raise UnreadableFile("This file couldn't be opened. It may be damaged or password-protected.") from e
    text = re.sub(r"\n{3,}", "\n\n", text.replace("\x00", "")).strip()[:MAX_CHARS]
    if len(text) < 40:
        raise UnreadableFile("No readable text was found. If it's a scan, upload the pages as images.")
    return text, MIMES[ext]


def make_chunks(text):
    return [Chunk(text=p) for p in RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150).split_text(text)]


STOP = set("all and any are but can did for had has her his how its may not one our out she the too two use was who why you "
           "about after also because been before being between both could does doing during each from further have having here "
           "into itself just more most other over same should some such than that their them then there these they this those "
           "through under until very what when where which while will with would your".split())


def _terms(text):
    """Lower-case words, with a simple plural ending removed so "cells" matches "cell"."""
    words = (w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w for w in re.findall(r"[a-z0-9]{3,}", text.lower()))
    return [w for w in words if w not in STOP]


def _passages(workspace_id):
    rows = Chunk.query.join(Document).filter(Document.workspace_id == workspace_id).order_by(Document.id, Chunk.id)
    return rows.with_entities(Chunk.text, Document.filename).all()


def _rank(counts, query, k):
    """Ranks passages with BM25, the standard keyword-relevance formula used by search engines. Returns their positions."""
    wanted = set(_terms(query))
    if not counts or not wanted:
        return []
    lengths = [sum(c.values()) or 1 for c in counts]
    average = sum(lengths) / len(counts)
    rarity = {w: math.log(1 + (len(counts) - n + 0.5) / (n + 0.5)) for w in wanted for n in [sum(w in c for c in counts)]}

    def score(i):
        return sum(rarity[w] * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * lengths[i] / average))
                   for w in wanted if (f := counts[i][w]))

    return [i for s, i in sorted(((score(i), i) for i in range(len(counts))), reverse=True)[:k] if s > 0]


def search(workspace_id, query, k=5):
    rows = _passages(workspace_id)
    return [{"filename": rows[i].filename, "text": rows[i].text} for i in _rank([Counter(_terms(r.text)) for r in rows], query, k)]


def material(workspace_id, topics):
    """The uploaded text to write from: all of it when it fits in one call, otherwise the passages that match the topics."""
    docs = Document.query.filter_by(workspace_id=workspace_id).order_by(Document.id)
    if sum(chars for (chars,) in docs.with_entities(Document.chars)) <= PART:
        return "\n\n".join(text for (text,) in docs.with_entities(Document.text))
    rows = _passages(workspace_id)
    counts = [Counter(_terms(r.text)) for r in rows]
    each = max(3, PART // 1000 // len(topics))
    picked = sorted({i for topic in topics for i in _rank(counts, topic, each)})
    if not picked:  # nothing shares a word with the topic ("quiz me on this"), so show a bit of everything
        return sample("\n\n".join(r.text for r in rows))
    return "\n[...]\n".join(rows[i].text for i in picked)


def parts(text):
    """Splits a long text into pieces of up to PART characters, at a line or word break where possible."""
    out = []
    while len(text) > PART:
        cut = max(text.rfind("\n", PART - 2000, PART), text.rfind(" ", PART - 200, PART))
        cut = cut if cut > 0 else PART
        out.append(text[:cut])
        text = text[cut:].lstrip()
    return [*out, text] if text else out


def sample(text, limit=PART):
    """Evenly spaced passages from a long text."""
    if len(text) <= limit:
        return text
    size, count = 2000, limit // 2000
    gap = (len(text) - size) / (count - 1)
    return "\n[...]\n".join(text[int(i * gap):int(i * gap) + size] for i in range(count))
