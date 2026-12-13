"""Retrieval eval: recall@k and MRR, overall and per dialect.

Only `status == "verified"` items are scored. `needs_review` items wait for
the regulation texts to be downloaded and an article to be checked by hand.

    python -m evals.retrieval_eval            # print report
    python -m evals.retrieval_eval --gate     # exit 1 if below evals/thresholds.json
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

from app.corpus import load_dir
from app.retrieval import BM25Retriever

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "evals" / "golden" / "v0.jsonl"
THRESHOLDS = ROOT / "evals" / "thresholds.json"
CORPUS = ROOT / "data" / "corpus"


def load_golden(path: Path = GOLDEN) -> list[dict]:
    """Load .jsonl, or a .csv with columns id,dialect,question,gold[,status].
    In CSV, `gold` holds one or more chunk ids separated by `|`.
    Rows with an empty question or gold are skipped (unfinished template rows)."""
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() != ".csv":
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    import csv
    import io
    items = []
    for row in csv.DictReader(io.StringIO(text)):
        q, gold = (row.get("question") or "").strip(), (row.get("gold") or "").strip()
        if not q or not gold:
            continue
        items.append({"id": row["id"].strip(), "dialect": row["dialect"].strip(), "question": q,
                      "gold": [g.strip() for g in gold.split("|") if g.strip()],
                      "status": (row.get("status") or "verified").strip()})
    return items


def lexicon_hash() -> str:
    """Fingerprint of the dialect lexicon, so a held-out score proves which version it used."""
    import hashlib
    from app.dialect import LEXICON
    blob = json.dumps(sorted(LEXICON.items()), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:12]


def hit(gold: list[str], ids: list[str]) -> int | None:
    """1-based rank of the first retrieved chunk matching any gold ref.
    A ref without '#' (doc-level) matches any chunk of that doc."""
    for rank, cid in enumerate(ids, 1):
        for g in gold:
            if cid == g or ("#" not in g and cid.split("#")[0] == g):
                return rank
    return None


def build_retriever(kind: str, stem: bool = True, model: str | None = None,
                    reranker: str | None = None):
    chunks = load_dir(CORPUS)
    bm25 = BM25Retriever(chunks, stem=stem)
    if kind == "bm25":
        return bm25, f"bm25(stem={stem})"
    from app.dense import DenseRetriever, HybridRetriever
    dense = DenseRetriever(chunks, model)
    if kind == "dense":
        return dense, f"dense({model})"
    hybrid = HybridRetriever([bm25, dense])
    if kind == "hybrid":
        return hybrid, f"hybrid-rrf(bm25 + {model})"
    from app.rerank import RerankedRetriever, Reranker
    return (RerankedRetriever(hybrid, Reranker(reranker), depth=20),
            f"hybrid-rrf(bm25 + {model}) -> rerank({reranker}, depth=20)")


def evaluate(k: int = 5, stem: bool = True, kind: str = "bm25", model: str | None = None,
             reranker: str | None = None, rewrite: bool = False, golden: Path = GOLDEN) -> dict:
    retriever, name = build_retriever(kind, stem, model, reranker)
    if rewrite:
        from app.dialect import RewritingRetriever
        retriever, name = RewritingRetriever(retriever), f"dialect-lexicon@{lexicon_hash()} -> {name}"
    items = [q for q in load_golden(golden) if q["status"] == "verified"]
    if not items:
        raise SystemExit(f"no verified questions in {golden}")
    by_dialect: dict[str, list[tuple[int, float]]] = defaultdict(list)
    latencies, misses, preds = [], [], []
    for q in items:
        t0 = time.perf_counter()
        ids = [h.chunk.id for h in retriever.search(q["question"], k=10)]
        latencies.append((time.perf_counter() - t0) * 1000)
        r = hit(q["gold"], ids)
        preds.append({"id": q["id"], "slices": {"dialect": q["dialect"]}, "gold_ids": q["gold"], "retrieved": ids})
        found = int(r is not None and r <= k)
        by_dialect[q["dialect"]].append((found, 1 / r if r else 0.0))
        if not found:
            misses.append({"id": q["id"], "question": q["question"], "top3": ids[:3]})

    def agg(rows):
        return {"n": len(rows), f"recall@{k}": round(sum(f for f, _ in rows) / len(rows), 3),
                "mrr@10": round(sum(m for _, m in rows) / len(rows), 3)}

    all_rows = [r for rows in by_dialect.values() for r in rows]
    return {
        "retriever": name,
        "golden": golden.name,
        "overall": agg(all_rows),
        "by_dialect": {d: agg(rows) for d, rows in sorted(by_dialect.items())},
        "latency_ms_p50": round(statistics.median(latencies), 3),
        "misses": misses,
        "_predictions": preds,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gate", action="store_true")
    ap.add_argument("--no-stem", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--retriever", choices=["bm25", "dense", "hybrid", "rerank"], default="bm25")
    ap.add_argument("--model", default="Omartificial-Intelligence-Space/GATE-AraBert-v1")
    ap.add_argument("--reranker", default="NAMAA-Space/GATE-Reranker-V1")
    ap.add_argument("--rewrite", action="store_true", help="dialect->MSA query expansion")
    ap.add_argument("--golden", type=Path, default=GOLDEN, help=".jsonl or .csv question file")
    ap.add_argument("--predictions", type=Path, help="write per-question JSONL for arabic-eval-gate")
    args = ap.parse_args()
    report = evaluate(stem=not args.no_stem, kind=args.retriever, model=args.model,
                      reranker=args.reranker, rewrite=args.rewrite, golden=args.golden)
    preds = report.pop("_predictions")
    if args.predictions:
        args.predictions.write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in preds),
                                    encoding="utf-8")
    text = json.dumps(report, ensure_ascii=False, indent=2)
    sys.stdout.buffer.write((text + "\n").encode("utf-8"))
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    if args.gate:
        th = json.loads(THRESHOLDS.read_text(encoding="utf-8"))
        got = report["overall"]["recall@5"]
        if got < th["min_recall@5"]:
            print(f"FAIL: recall@5 {got} < {th['min_recall@5']}", file=sys.stderr)
            return 1
        print(f"PASS: recall@5 {got} >= {th['min_recall@5']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
