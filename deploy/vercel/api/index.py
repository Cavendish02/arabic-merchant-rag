"""Vercel Python function: the FastAPI app (BM25 retrieval + Groq answers) under /api.

The Python package lives in api/_lib (underscore: Vercel does not turn it into functions),
so it doesn't clash with the Next.js app/ directory at the project root.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "_lib"))

from fastapi import FastAPI  # noqa: E402

from app.main import app as core  # noqa: E402

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/api", core)
