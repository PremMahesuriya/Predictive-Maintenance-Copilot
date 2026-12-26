"""python -m copilot.eval_rag   -> Recall@k: how often a correct page is in the top k

A question can have several correct pages, because some manuals repeat each other.
Finding any one of them counts as a hit.
"""
import json

from .config import ROOT
from .rag import Retriever

QUESTIONS = ROOT / "eval" / "questions.jsonl"


def load_questions(path=QUESTIONS):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def first_hit(retriever, question, k):
    """Position of the first correct result, or None if it is not in the top k."""
    correct = {(a["source"], a["section"]) for a in question["answers"]}
    for rank, (c, _) in enumerate(retriever.search(question["question"], k), 1):
        if (c.source, c.section) in correct:
            return rank
    return None


def recall_at(k, retriever, questions):
    return sum(first_hit(retriever, q, k) is not None for q in questions) / len(questions)


if __name__ == "__main__":
    questions, r = load_questions(), Retriever(method="hybrid")
    known = {(c.source, c.section) for c in r.chunks}
    missing = {(a["source"], a["section"]) for q in questions for a in q["answers"]} - known
    if missing:
        raise SystemExit(f"Answers not found in data/manuals: {sorted(missing)}\nSee docs/manuals.md")
    print(f"{len(questions)} questions, {len(r.chunks)} chunks")
    for r.method in ("keyword", "hybrid", "embedding"):  # hybrid loads what the other two need
        print(f"{r.method:10}", *(f"Recall@{k} {recall_at(k, r, questions):.2f}" for k in (1, 3, 5)))
    print("\nNot found in the top 5 by embedding search:")
    for q in questions:
        if first_hit(r, q, 5) is None:
            print("-", q["question"])
