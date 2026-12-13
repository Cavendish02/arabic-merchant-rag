"""Deploy the live demo to Vercel (Hobby plan: free, no card).

Next.js serves the page; one Python function (deploy/vercel/api/index.py) serves the
FastAPI app under /api with BM25 retrieval, and answers come from Groq's free tier.
Hybrid retrieval needs more memory than a free function, so the demo runs BM25.

    python scripts/deploy_vercel.py            # needs VERCEL_TOKEN and GROQ_API_KEY in .env
    python scripts/deploy_vercel.py --dry-run  # build the bundle and list it
    python scripts/deploy_vercel.py --out DIR  # build the bundle into DIR (for local testing)
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.generate import _load_dotenv  # noqa: E402

PROJECT = "waha-assistant"
SKIP = shutil.ignore_patterns("node_modules", ".next", "__pycache__", "*.pyc", "next-env.d.ts",
                              "*.tsbuildinfo", "Dockerfile", ".dockerignore", ".vercel")


def bundle(dst: Path) -> None:
    shutil.copytree(ROOT / "web", dst, ignore=SKIP, dirs_exist_ok=True)
    shutil.copytree(ROOT / "deploy" / "vercel", dst, ignore=SKIP, dirs_exist_ok=True)
    lib = dst / "api" / "_lib"
    shutil.copytree(ROOT / "app", lib / "app", ignore=SKIP)
    for rel in ("data/corpus", "data/store_api"):
        shutil.copytree(ROOT / rel, lib / rel, ignore=SKIP)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    _load_dotenv()

    if args.out:
        if args.out.exists():
            shutil.rmtree(args.out)
        bundle(args.out)
        print(args.out)
        return 0

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        dst = Path(tmp) / PROJECT
        bundle(dst)
        files = sorted(p.relative_to(dst).as_posix() for p in dst.rglob("*") if p.is_file())
        print(f"{len(files)} files in bundle")
        if args.dry_run:
            print("\n".join(files))
            return 0
        token, groq = os.getenv("VERCEL_TOKEN"), os.getenv("GROQ_API_KEY")
        if not token or not groq:
            sys.exit("VERCEL_TOKEN and GROQ_API_KEY must be set (put them in .env)")
        model = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
        cmd = ["npx", "--yes", "vercel@latest", "deploy", "--prod", "--yes", "--token", token,
               "--env", f"GROQ_API_KEY={groq}", "--env", f"LLM_MODEL={model}", "--env", "RETRIEVER=bm25"]
        out = subprocess.run(cmd, cwd=dst, text=True, capture_output=True, shell=os.name == "nt")
        log = (out.stdout + out.stderr).replace(token, "***").replace(groq, "***")
        print(log[-3000:])
        return out.returncode


if __name__ == "__main__":
    raise SystemExit(main())
