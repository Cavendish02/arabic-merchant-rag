"""End-to-end answer eval: retrieval -> LLM (Groq free tier or local Ollama) -> citation check.

Metrics per dialect:
- correct_citation: the answer cites a gold article
- refusal_rate: the assistant refused (no valid citation, or the model said it doesn't know)
- hallucinated_citation_rate: the model cited an id that was not retrieved (dropped in code)
- latency p50/p95 and tokens; cost is $0 (free tier or local model)

Each answer is also written to a .jsonl, so a sample can be reviewed by hand for faithfulness.

    python -m evals.answer_eval --golden evals/golden/heldout_v1.csv --out evals/results/answers-heldout
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path


from app.generate import answer, generator_name
from evals.retrieval_eval import GOLDEN, build_retriever, hit, load_golden


def pct(xs: list[float], p: float) -> float:
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(p * len(xs)))], 1)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--golden", type=Path, default=GOLDEN)
    ap.add_argument("--retriever", default="hybrid", choices=["bm25", "hybrid"])
    ap.add_argument("--model", default="Omartificial-Intelligence-Space/GATE-AraBert-v1")
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--sleep", type=float, default=2.5, help="seconds between LLM calls (free-tier rate limits)")
    ap.add_argument("--out", type=Path, required=True, help="path prefix for .json and .jsonl")
    args = ap.parse_args()

    retriever, rname = build_retriever(args.retriever, model=args.model)
    items = [q for q in load_golden(args.golden) if q["status"] == "verified"]
    if args.limit:
        items = items[: args.limit]

    # Retrieve everything first, then free the embedding model: on an 8 GB machine
    # the embedding model and the LLM do not fit in RAM together.
    all_hits = [retriever.search(q["question"], args.k) for q in items]
    del retriever
    import gc
    gc.collect()

    rows, by_d = [], defaultdict(list)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(f"{args.out}.jsonl", "w", encoding="utf-8") as f:
        for i, (q, hits) in enumerate(zip(items, all_hits), 1):
            if i > 1 and args.sleep:
                time.sleep(args.sleep)
            a = answer(q["question"], hits)
            row = {
                "id": q["id"], "dialect": q["dialect"], "question": q["question"], "gold": q["gold"],
                "retrieved": [h.chunk.id for h in hits], "retrieval_hit": hit(q["gold"], [h.chunk.id for h in hits]) is not None,
                "answer": a.text, "citations": a.citations, "refused": a.refused,
                "dropped_citations": a.dropped_citations, "correct_citation": hit(q["gold"], a.citations) is not None,
                "latency_ms": a.latency_ms, "prompt_tokens": a.prompt_tokens, "output_tokens": a.output_tokens,
            }
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            rows.append(row)
            by_d[q["dialect"]].append(row)
            print(f"[{i}/{len(items)}] {q['id']} cite_ok={row['correct_citation']} refused={a.refused} {a.latency_ms:.0f}ms",
                  file=sys.stderr, flush=True)

    def agg(rs):
        n = len(rs)
        return {
            "n": n,
            "retrieval_hit@k": round(sum(r["retrieval_hit"] for r in rs) / n, 3),
            "correct_citation": round(sum(r["correct_citation"] for r in rs) / n, 3),
            "refusal_rate": round(sum(r["refused"] for r in rs) / n, 3),
            "hallucinated_citation_rate": round(sum(bool(r["dropped_citations"]) for r in rs) / n, 3),
        }

    report = {
        "generator": generator_name(), "retriever": rname, "k": args.k, "golden": args.golden.name,
        "overall": agg(rows), "by_dialect": {d: agg(rs) for d, rs in sorted(by_d.items())},
        "latency_ms_p50": pct([r["latency_ms"] for r in rows], 0.5),
        "latency_ms_p95": pct([r["latency_ms"] for r in rows], 0.95),
        "avg_prompt_tokens": round(statistics.mean(r["prompt_tokens"] for r in rows)),
        "avg_output_tokens": round(statistics.mean(r["output_tokens"] for r in rows)),
        "cost_per_answer_usd": 0.0,
    }
    text = json.dumps(report, ensure_ascii=False, indent=2)
    Path(f"{args.out}.json").write_text(text, encoding="utf-8")
    sys.stdout.buffer.write((text + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
