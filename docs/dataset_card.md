---
license: mit
language:
  - ar
task_categories:
  - question-answering
  - text-retrieval
tags:
  - arabic
  - dialects
  - gulf-arabic
  - egyptian-arabic
  - rag
  - e-commerce
  - evaluation
pretty_name: Arabic E-commerce Dialect RAG Eval
size_categories:
  - n<1K
---

# Arabic E-commerce Dialect RAG Eval (v0)

Customer questions to a (fictional) Saudi online store in **MSA, Gulf and Egyptian Arabic**, each labelled with the policy article that answers it. Built to measure how retrieval-augmented assistants hold up across dialects.

## Contents
| Split | File | Questions | Dialects | How it was written |
| --- | --- | --- | --- | --- |
| dev | `v0.jsonl` | 42 store-policy questions (+8 regulation questions marked `needs_review`, not scored) | 14 per dialect | 14 intents, each in 3 dialects, by the author |
| heldout | `heldout_v1.csv` | 60 | 20 per dialect | Written blind by a separate model run that saw only the policy texts, never the system or the dev set; covers all 26 articles |

Corpus: 26 policy articles of the fictional store "واحة" (`data/corpus/store/*.md`, MIT). Citation ids look like `store/returns#3`.

## Baselines (recall@5, measured 2026-12-12, CPU)
| Retriever | dev | heldout | heldout Egyptian |
| --- | --- | --- | --- |
| BM25 | 0.786 | 0.633 | 0.55 |
| Hybrid BM25 + GATE-AraBert-v1 (RRF) | 0.952 | 0.917 | 0.85 |

## Limitations
- Small: the per-dialect scores move by 0.05–0.07 per question.
- Store policies are fictional; installment terms do not describe any real provider.
- The held-out questions were written by an LLM from the policy texts; article ids are validated by the test suite.
