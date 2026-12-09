"""Reading uploaded files, and finding the passages that answer a question."""
import io
import math
import re
from collections import Counter
from pathlib import Path

import docx2txt
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from agent_learn_api.models import Chunk, Document
from agent_learn_api.utils import ai

MIMES = {".pdf": "application/pdf", ".txt": "text/plain", ".md": "text/plain",
         ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
         ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
MAX_CHARS = 250_000


class UnreadableFile(Exception):
    pass


def read_file(user_id, filename, data):
    ext = Path(filename).suffix.lower()
    if ext not in MIMES:
        raise UnreadableFile("Use a PDF, Word (.docx), text or image (PNG, JPG) file.")
    try:
        if ext == ".pdf":
            text = "\n\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages[:200])
        elif ext == ".docx":
            text = docx2txt.process(io.BytesIO(data))
        elif ext in (".txt", ".md"):
            text = data.decode("utf-8", errors="replace")
        else:
            text = ai.read_image(user_id, data, MIMES[ext])
    except ai.AIUnavailable:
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


def search(workspace_id, query, k=5):
    """Ranks passages with BM25, the standard keyword-relevance formula used by search engines."""
    rows = Chunk.query.join(Document).filter(Document.workspace_id == workspace_id).with_entities(Chunk.text, Document.filename).all()
    wanted = set(_terms(query))
    if not rows or not wanted:
        return []
    counts = [Counter(_terms(r.text)) for r in rows]
    lengths = [sum(c.values()) or 1 for c in counts]
    average = sum(lengths) / len(rows)
    rarity = {w: math.log(1 + (len(rows) - n + 0.5) / (n + 0.5)) for w in wanted for n in [sum(w in c for c in counts)]}

    def score(i):
        return sum(rarity[w] * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * lengths[i] / average))
                   for w in wanted if (f := counts[i][w]))

    ranked = sorted(((score(i), i) for i in range(len(rows))), reverse=True)[:k]
    return [{"filename": rows[i].filename, "text": rows[i].text} for s, i in ranked if s > 0]


def sample(text, limit=24_000):
    """A long document is represented by evenly spaced passages."""
    if len(text) <= limit:
        return text
    size, count = 2000, limit // 2000
    gap = (len(text) - size) / (count - 1)
    return "\n[...]\n".join(text[int(i * gap):int(i * gap) + size] for i in range(count))
