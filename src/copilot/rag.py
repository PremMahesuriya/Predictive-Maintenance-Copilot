"""Split manuals into chunks and search them.

keyword    TF-IDF: matches the same words
embedding  a small local model: matches similar meaning
hybrid     both lists merged by rank (RRF)
"""
import hashlib
import json
import logging
import os
import re
from dataclasses import dataclass
from itertools import zip_longest

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from .config import EMBEDDING_DIR, MANUALS

logging.getLogger("pypdf").setLevel(logging.ERROR)  # hide long font warnings; the text reads fine

# A sentence ends at its full stop (figure captions are in capitals), at a bullet, or at the
# "X" that marks how often a checklist item is due.
SENTENCE_END = re.compile(r"(?:(?<=[a-z0-9)][.!?])|(?<=[A-Z]{2}[.!?]))\s+(?=[A-Z(])|\s•\s|\sX\s(?=[A-Z])")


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


def read_pdf(path, size=900, overlap=150, shortest=200):
    """Pieces under 200 characters are skipped: they are captions and leftovers with no advice."""
    for n, text in enumerate(pdf_pages(path), 1):
        for start in range(0, len(text), size - overlap):
            piece = text[start:start + size]
            if len(piece) >= shortest:
                yield Chunk(path.name, f"page {n}", piece)


class Embedder:
    """BAAI/bge-small-en-v1.5, run locally. Downloads about 67 MB the first time."""
    name = "BAAI/bge-small-en-v1.5"

    def __init__(self):
        from fastembed import TextEmbedding

        threads = max((os.cpu_count() or 2) - 2, 1)
        self.model = TextEmbedding(self.name, cache_dir=str(EMBEDDING_DIR), threads=threads)

    def passages(self, texts):
        return np.array(list(self.model.passage_embed(texts, batch_size=32)))

    def query(self, text):
        return next(iter(self.model.query_embed(text)))


def saved_vectors(folder, texts, embedder):
    """Embedding every chunk is slow, so vectors are saved until the text or model changes."""
    key = hashlib.sha256("\0".join([embedder.name, *texts]).encode()).hexdigest()
    cache = folder / ".cache" / "vectors.npz"
    if cache.exists():
        with np.load(cache) as saved:
            if str(saved["key"]) == key:
                return saved["vectors"]
    vectors = embedder.passages(texts)
    cache.parent.mkdir(exist_ok=True)
    np.savez(cache, key=key, vectors=vectors)
    return vectors


def merge(rankings, k=60):
    """Reciprocal rank fusion: items near the top of several lists win. k=60 is the usual value."""
    total = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, 1):
            total[item] = total.get(item, 0) + 1 / (k + rank)
    return sorted(total.items(), key=lambda pair: -pair[1])


class Retriever:
    def __init__(self, folder=MANUALS, method="keyword", embedder=None):
        if method not in ("keyword", "embedding", "hybrid"):
            raise ValueError(f"Unknown search method: {method}")
        self.method = method
        self.chunks = [c for p in sorted(folder.glob("*.md")) for c in read_markdown(p)]
        self.chunks += [c for p in sorted(folder.glob("*.pdf")) for c in read_pdf(p)]
        if not self.chunks:
            raise ValueError(f"No manuals found in {folder}")
        texts = [f"{c.section} {c.text}" for c in self.chunks]
        if method != "embedding":
            self.vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
            self.matrix = self.vec.fit_transform(texts)
        if method != "keyword":
            self.embedder = embedder or Embedder()
            self.vectors = saved_vectors(folder, [c.text for c in self.chunks], self.embedder)

    def keyword(self, query, k):
        s = (self.matrix @ self.vec.transform([query]).T).toarray().ravel()
        return [(int(i), float(s[i])) for i in s.argsort()[::-1][:k] if s[i] > 0]

    def embedding(self, query, k):
        s = self.vectors @ self.embedder.query(query)
        return [(int(i), float(s[i])) for i in s.argsort()[::-1][:k]]

    def rank(self, query, k):
        if self.method != "hybrid":
            return getattr(self, self.method)(query, k)
        depth = max(k, 50)
        return merge([[i for i, _ in find(query, depth)] for find in (self.keyword, self.embedding)])[:k]

    def search(self, query, k=3):
        return [(self.chunks[i], s) for i, s in self.rank(query, k)]

    def search_many(self, queries, k=3, allowed=lambda chunk: True):
        """Take the best new page for each query in turn, so that every query is represented.
        Returns (chunk, score, position of the query that found it)."""
        lists = [[(c, s, n) for c, s in self.search(q, len(self.chunks)) if allowed(c)][:20]
                 for n, q in enumerate(queries)]
        found, pages = [], set()
        for round_ in zip_longest(*lists):
            for chunk, s, n in filter(None, round_):
                if (chunk.source, chunk.section) not in pages:
                    pages.add((chunk.source, chunk.section))
                    found.append((chunk, s, n))
        return found[:k]

    def excerpt(self, chunk, query, length=2):
        """The sentences in a chunk that fit the query best. Chunks are cut by length, so the
        first and last pieces are often half sentences and are left out when possible."""
        parts = [re.sub(r"^\(\w\)\s+", "", p.strip()) for p in SENTENCE_END.split(chunk.text)]
        whole = [p for p in parts[1:-1] if len(p) > 25 and not p.isupper()] or parts  # no captions
        whole = [p if p[-1:] in ".!?:" else p + "." for p in whole]
        spans = [" ".join(whole[i:i + length]) for i in range(max(len(whole) - length + 1, 1))]
        if self.method == "keyword":
            fit = (self.vec.transform(spans) @ self.vec.transform([query]).T).toarray().ravel()
        else:
            fit = self.embedder.passages(spans) @ self.embedder.query(query)
        return spans[int(fit.argmax())]
