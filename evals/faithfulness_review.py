"""Build a manual faithfulness review sheet from an answer_eval .jsonl, and score it.

1) Sample:  python -m evals.faithfulness_review sample evals/results/answers-heldout.jsonl --n 30
   -> writes <file>.review.csv with the question, answer and the cited article text.
2) A human fills `faithful` (1 = every claim is supported by the cited text, 0 = not)
   and optionally `note`. Refusals are skipped.
3) Score:   python -m evals.faithfulness_review score evals/results/answers-heldout.review.csv

The same sheet can later be compared with an LLM judge to report judge/human agreement.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

from app.corpus import load_dir
from evals.retrieval_eval import CORPUS

FIELDS = ["id", "dialect", "question", "answer", "citations", "cited_text", "faithful", "note"]


def sample(path: Path, n: int, seed: int = 7) -> Path:
    text = {c.id: f"{c.title}: {c.text}" for c in load_dir(CORPUS)}
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = [r for r in rows if not r["refused"]]
    random.Random(seed).shuffle(rows)
    out = path.with_suffix(".review.csv")
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows[:n]:
            w.writerow({"id": r["id"], "dialect": r["dialect"], "question": r["question"], "answer": r["answer"],
                        "citations": "|".join(r["citations"]),
                        "cited_text": "\n".join(text.get(c, "") for c in r["citations"]),
                        "faithful": "", "note": ""})
    return out


def score(path: Path) -> dict:
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    done = [r for r in rows if r["faithful"].strip() in {"0", "1"}]
    by_d = defaultdict(list)
    for r in done:
        by_d[r["dialect"]].append(int(r["faithful"]))
    rate = lambda xs: round(sum(xs) / len(xs), 3) if xs else None  # noqa: E731
    return {"reviewed": len(done), "of": len(rows), "faithfulness": rate([int(r["faithful"]) for r in done]),
            "by_dialect": {d: {"n": len(v), "faithfulness": rate(v)} for d, v in sorted(by_d.items())}}


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("answers", type=Path)
    s.add_argument("--n", type=int, default=30)
    sc = sub.add_parser("score")
    sc.add_argument("sheet", type=Path)
    a = ap.parse_args()
    if a.cmd == "sample":
        print(sample(a.answers, a.n))
    else:
        sys.stdout.buffer.write((json.dumps(score(a.sheet), ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
