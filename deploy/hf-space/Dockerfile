# One container for a Hugging Face Docker Space: Next.js on :7860 (public),
# FastAPI with hybrid retrieval on 127.0.0.1:8000 (private). Built by scripts/deploy_space.py.

FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
ENV API_URL=http://127.0.0.1:8000 NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONUTF8=1 \
    HOME=/home/user HF_HOME=/home/user/hf EMB_CACHE=/home/user/cache \
    RETRIEVER=hybrid NODE_ENV=production NEXT_TELEMETRY_DISABLED=1
RUN useradd -m -u 1000 user
WORKDIR /home/user/app

COPY --from=web /usr/local/bin/node /usr/local/bin/node
COPY requirements.txt requirements-ml.txt ./
RUN pip install --no-cache-dir torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir -r requirements.txt -r requirements-ml.txt

COPY --chown=user app ./app
COPY --chown=user data/corpus ./data/corpus
COPY --chown=user data/store_api ./data/store_api
COPY --chown=user --from=web /web/.next/standalone ./web
COPY --chown=user --from=web /web/.next/static ./web/.next/static
COPY --chown=user start.sh ./start.sh

USER user
# Bake the embedding model and the corpus embeddings into the image: no cold download on start.
RUN python -c "from app.main import retriever; r = retriever(); assert type(r).__name__ == 'HybridRetriever', r"

EXPOSE 7860
CMD ["sh", "start.sh"]
