"""Split manuals into chunks and search them.

This is a TF-IDF baseline that needs no API key. In Phase 3, add embeddings
and compare them with this baseline using eval_rag.py.
"""
import json
import logging
import re
from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer

from .config import MANUALS

logging.getLogger("pypdf").setLevel(logging.ERROR)  # hide long font warnings; the text reads fine


@dataclass
class Chunk:
    source: str
    section: str
    text: str


def read_markdown(path):
    for part in re.split(r"^## ", path.read_text(encoding="utf-8"), flags=re.M)[1:]:
        title, _, body = part.partition("\n")
        yield Chunk(path.name, title.strip(), body.strip())


def extract_pages(path):
    from pypdf import PdfReader

    return [" ".join((page.extract_text() or "").split()) for page in PdfReader(path).pages]


def pdf_pages(path):
    """Text of each page. Reading a PDF is slow, so the text is saved until the file changes."""
    cache = path.parent / ".cache" / f"{path.name}.json"
    stamp = [path.stat().st_size, path.stat().st_mtime_ns]
    if cache.exists():
        saved = json.loads(cache.read_text(encoding="utf-8"))
        if saved["stamp"] == stamp:
            return saved["pages"]
    pages = extract_pages(path)
    cache.parent.mkdir(exist_ok=True)
    cache.write_text(json.dumps({"stamp": stamp, "pages": pages}), encoding="utf-8")
    return pages


def read_pdf(path, size=900, overlap=150):
    for n, text in enumerate(pdf_pages(path), 1):
        for start in range(0, len(text), size - overlap):
            yield Chunk(path.name, f"page {n}", text[start:start + size])


class Retriever:
    def __init__(self, folder=MANUALS):
        self.chunks = [c for p in sorted(folder.glob("*.md")) for c in read_markdown(p)]
        self.chunks += [c for p in sorted(folder.glob("*.pdf")) for c in read_pdf(p)]
        if not self.chunks:
            raise ValueError(f"No manuals found in {folder}")
        self.vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        self.matrix = self.vec.fit_transform(f"{c.section} {c.text}" for c in self.chunks)

    def search(self, query, k=3):
        s = (self.matrix @ self.vec.transform([query]).T).toarray().ravel()
        return [(self.chunks[i], float(s[i])) for i in s.argsort()[::-1][:k] if s[i] > 0]
