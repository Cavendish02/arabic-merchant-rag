"""Deploy the live demo to a Hugging Face Docker Space (free CPU tier, no card).

Builds a clean bundle (API + web + Space Dockerfile), creates the Space if needed,
stores GROQ_API_KEY as a Space secret, and uploads. Tokens come from the
environment or the repo's .env and are never written to the bundle.

    python scripts/deploy_space.py --space <hf-username>/waha-assistant
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.generate import _load_dotenv  # noqa: E402  (reads .env into os.environ)

SPACE_README = """---
title: Waha Arabic Store Assistant
emoji: 🌴
colorFrom: green
colorTo: yellow
sdk: docker
app_port: 7860
pinned: false
license: mit
short_description: Arabic store assistant for MSA, Gulf and Egyptian dialects
---

# واحة: مساعد متجر يفهم لهجتك

Arabic e-commerce assistant. Ask in MSA, Gulf or Egyptian Arabic; it answers from the store's
policies and cites the exact article. The store "واحة" and its policies are fictional.

Source and evaluation: https://github.com/Cavendish02/arabic-merchant-rag
"""

INCLUDE = ["app", "data/corpus", "data/store_api", "web", "requirements.txt", "requirements-ml.txt"]
SKIP = shutil.ignore_patterns("node_modules", ".next", "__pycache__", "*.pyc", "next-env.d.ts", "*.tsbuildinfo")


def bundle(dst: Path) -> None:
    for rel in INCLUDE:
        src = ROOT / rel
        if src.is_dir():
            shutil.copytree(src, dst / rel, ignore=SKIP)
        else:
            (dst / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst / rel)
    for name in ("Dockerfile", "start.sh"):
        shutil.copy2(ROOT / "deploy" / "hf-space" / name, dst / name)
    (dst / "README.md").write_text(SPACE_README, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--space", required=True, help="<user>/<space-name>")
    ap.add_argument("--dry-run", action="store_true", help="build the bundle and list it, upload nothing")
    args = ap.parse_args()

    _load_dotenv()
    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp)
        bundle(dst)
        files = sorted(p.relative_to(dst).as_posix() for p in dst.rglob("*") if p.is_file())
        print(f"{len(files)} files in bundle")
        if args.dry_run:
            print("\n".join(files))
            return 0

        token = os.getenv("HF_TOKEN")
        if not token:
            sys.exit("HF_TOKEN is not set (put it in .env)")
        from huggingface_hub import HfApi

        api = HfApi(token=token)
        api.create_repo(args.space, repo_type="space", space_sdk="docker", exist_ok=True)
        if os.getenv("GROQ_API_KEY"):
            api.add_space_secret(args.space, "GROQ_API_KEY", os.environ["GROQ_API_KEY"])
        api.add_space_variable(args.space, "LLM_MODEL", os.getenv("LLM_MODEL", "openai/gpt-oss-120b"))
        api.upload_folder(folder_path=str(dst), repo_id=args.space, repo_type="space",
                          commit_message="Deploy from arabic-merchant-rag")
    print(f"https://huggingface.co/spaces/{args.space}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
