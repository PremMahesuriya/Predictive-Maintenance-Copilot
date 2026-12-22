"""Split manuals into chunks and search them.

This is a TF-IDF baseline that needs no API key. In Phase 3, add embeddings
and compare them with this baseline using eval_rag.py.
"""
import re
from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer

from .config import MANUALS


@dataclass
class Chunk:
    source: str
    section: str
    text: str


def read_markdown(path):
    for part in re.split(r"^## ", path.read_text(encoding="utf-8"), flags=re.M)[1:]:
        title, _, body = part.partition("\n")
        yield Chunk(path.name, title.strip(), body.strip())


def read_pdf(path, size=900, overlap=150):
    from pypdf import PdfReader

    for n, page in enumerate(PdfReader(path).pages, 1):
        text = " ".join((page.extract_text() or "").split())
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
