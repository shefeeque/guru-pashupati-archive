#!/usr/bin/env bash
# Full refresh: channel -> metadata -> transcripts -> dataset -> build -> deploy.
# Safe to re-run at any time: every stage is resumable and cache-backed.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== 1/6 ingest channel + playlists"
python3 scripts/ingest_youtube.py --playlists

echo "== 2/6 metadata (cached per video)"
python3 scripts/fetch_metadata.py

echo "== 3/6 transcripts (skips known-missing, retries throttled)"
python3 scripts/fetch_transcripts.py --retry-failed

echo "== 4/6 clean transcripts"
python3 scripts/build_transcripts.py

echo "== 5/6 build dataset"
python3 scripts/build_dataset.py

echo "== 6/6 build + deploy"
cd site
npm run build
cd ..
npx --yes wrangler pages deploy site/dist \
  --project-name guru-pashupati-archive --branch main --commit-dirty=true

echo "== done"
