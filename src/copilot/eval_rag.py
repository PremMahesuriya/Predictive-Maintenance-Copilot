"""python -m copilot.eval_rag   -> Recall@k: how often the right section is in the top k"""
import json

from .config import ROOT
from .rag import Retriever


def recall_at(k, retriever, questions):
    found = sum(any((c.source, c.section) == (q["source"], q["section"])
                    for c, _ in retriever.search(q["question"], k)) for q in questions)
    return found / len(questions)


if __name__ == "__main__":
    lines = (ROOT / "eval" / "questions.jsonl").read_text(encoding="utf-8").splitlines()
    questions = [json.loads(line) for line in lines if line.strip()]
    r = Retriever()
    print(f"{len(questions)} questions, {len(r.chunks)} chunks")
    for k in (1, 3, 5):
        print(f"Recall@{k}: {recall_at(k, r, questions):.2f}")
