# Wāha · Arabic e-commerce assistant

[![ci](https://github.com/Cavendish02/arabic-merchant-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/Cavendish02/arabic-merchant-rag/actions/workflows/ci.yml) [![license: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Arabic-speaking online shoppers ask in their own dialect: MSA, Gulf or Egyptian Arabic. Wāha answers them from the store's own policies (shipping, returns, payments, invoices) and shows the exact article each answer comes from. Every retrieval change is measured per dialect on a blind held-out set, and CI blocks regressions.

**Live demo: [waha-assistant.vercel.app](https://waha-assistant.vercel.app)** (runs on free tiers: BM25 retrieval on Vercel, answers from Groq; the numbers below are for the hybrid default).

![Wāha: a customer asks in Egyptian Arabic and the assistant answers with the cited policy article](docs/img/hero-desktop.png)

## Highlights
- **Finds the right policy article for 91.7% of unseen questions** (recall@5, 60 blind held-out questions). BM25 with Arabic normalization gets 63.3%. Egyptian Arabic, the hardest dialect, goes from 0.55 to 0.85.
- **Grounded answers: 83.3% cite the right article, 0 invented citations** (same 60 held-out questions, end to end). When the right article isn't retrieved, the assistant refuses instead of guessing. Every citation is checked in code.
- **Agent tools over MCP:** `search_policies`, `get_article`, `order_status` (verified by phone digits) and `check_invoice_fields` (VAT number format, 15% VAT arithmetic, required fields).
- **Evaluation as a product feature:** per-dialect golden sets, a held-out set written blind by an isolated model run, and a CI gate on recall.
- **$0 to run:** local embeddings on a laptop CPU; answers from `gpt-oss-120b` on Groq's free tier, or a local model through Ollama. No paid APIs.
- **Production setup:** FastAPI, Docker images for the API and the web app, GitHub Actions (tests, eval gate, web build, Docker build, secret scanning).

## Results
Held-out set: `evals/golden/heldout_v1.csv`, 60 questions, 20 per dialect, covering all 26 policy articles. An isolated model run wrote it from the policy texts only. It never saw the code or the development questions. Measured 2026-12-12 on a laptop CPU.

| Retriever | recall@5 | MSA | Gulf | Egyptian | MRR@10 | p50 latency |
| --- | --- | --- | --- | --- | --- | --- |
| BM25 (Arabic-normalized) | 0.633 | 0.65 | 0.70 | 0.55 | 0.502 | <1 ms |
| Dense (GATE-AraBert-v1) | 0.883 | 0.95 | 0.95 | 0.75 | 0.714 | 432 ms |
| **Hybrid: BM25 + GATE, RRF (default)** | **0.917** | **1.00** | **0.90** | **0.85** | 0.706 | 360 ms |

One question is worth 0.05 per dialect.

```bash
python -m evals.retrieval_eval --retriever hybrid --golden evals/golden/heldout_v1.csv
```

**Answers, end to end** (hybrid retrieval, top 3 articles, `openai/gpt-oss-120b` on Groq, temperature 0). Measured 2026-12-12; per-question answers in `evals/results/answers-heldout-gptoss.jsonl`.

| | Overall | MSA | Gulf | Egyptian |
| --- | --- | --- | --- | --- |
| Cites a correct article | **0.833** | 0.90 | 0.80 | 0.80 |
| Right article among the 3 retrieved | 0.850 | 0.90 | 0.85 | 0.80 |
| Refused | 0.117 | 0.05 | 0.15 | 0.15 |
| Cited an article it wasn't given | **0.000** | 0 | 0 | 0 |

Of the 10 misses, 7 are refusals on questions where retrieval missed the article, which is the intended behavior; 3 are wrong answers. Latency p50 0.8 s, p95 2.4 s; about 420 prompt and 70 output tokens per answer.

```bash
python -m evals.answer_eval --golden evals/golden/heldout_v1.csv --out evals/results/answers-heldout
```

## Engineering decisions
Each decision below is backed by a measurement.
- **Hybrid retrieval.** Fusing BM25 with Arabic sentence embeddings (reciprocal rank fusion) beat dense retrieval alone: +0.034 recall@5 overall and +0.10 on Egyptian, at lower latency.
- **A blind held-out set separate from tuning.** Dialect handling was tuned on a dev set, then judged only on unseen questions. A dialect-to-MSA lexicon scored high on the dev set but added just +0.05 on held-out questions, so it was kept out of the default pipeline (`--rewrite` in the eval).
- **No reranker in the default path.** A cross-encoder (GATE-Reranker-V1) did not improve recall on the dev set and was about 21× slower on CPU.
- **Article-level chunks.** One chunk per policy article, so the chunk id (`store/returns#3`) is the citation the customer sees.

## How it works
```
question ─► normalize ─► BM25 ─────────┐
                                       ├─► RRF ─► top-k articles ─► LLM ───────► citation check ─► answer + sources
          ─► Arabic embeddings (GATE) ─┘                                              └─ no valid citation → refusal
MCP server: search_policies · get_article · order_status · check_invoice_fields
```
| Path | What it does |
| --- | --- |
| `app/normalize.py` | Arabic normalization: diacritics, tatweel, alef, yeh, teh marbuta, hamza seats, Arabic-Indic digits, light prefix stripping |
| `app/bm25.py`, `app/dense.py` | BM25, dense retrieval and RRF hybrid fusion |
| `app/generate.py` | Prompting with passages as data (`<passage id>` tags), citation validation, refusal |
| `app/tools.py`, `app/mcp_server.py` | The four agent tools, served over MCP (stdio) |
| `app/main.py` | FastAPI: `/search`, `/ask`, `/health` |
| `web/` | Next.js 16, Tailwind v4, RTL landing page with a live demo conversation |
| `evals/` | Retrieval eval with CI gate, answer eval (citation accuracy, refusals, latency, cost), faithfulness review sheet |
| `data/corpus/store/` | 26 policy articles of the fictional store "واحة" |

## Run it
```bash
cp .env.example .env                  # add a free GROQ_API_KEY for generated answers
docker compose up                     # API on :8000/docs (BM25), web on :3000

# Or fully local answers with Ollama (leave GROQ_API_KEY empty)
docker compose --profile llm up && docker compose exec ollama ollama pull qwen2.5:3b

# Hybrid retrieval locally
pip install -r requirements.txt -r requirements-ml.txt
RETRIEVER=hybrid uvicorn app.main:app --port 8000

pip install -r requirements-dev.txt && pytest
python -m evals.retrieval_eval --gate   # the CI gate
python -m app.mcp_server                # MCP over stdio
```

## Author
Mohammed Abdullah · [GitHub](https://github.com/Cavendish02). Solo project: design, retrieval, evaluation, API, MCP tools and web app.
