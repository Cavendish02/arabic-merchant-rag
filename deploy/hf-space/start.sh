#!/bin/sh
# API stays private on localhost; the web app is the only public port.
set -e
uvicorn app.main:app --host 127.0.0.1 --port 8000 &
# Load the retriever before the first visitor asks (/health builds it).
(sleep 4; python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=120)" || true) &
cd web
PORT=7860 HOSTNAME=0.0.0.0 exec node server.js
