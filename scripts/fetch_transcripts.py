#!/usr/bin/env python3
"""
Download YouTube auto-captions (json3) for every video in the dataset.

Cache: data/transcripts/raw/<id>.<lang>.json3
Resumable: a video with any existing .json3 is skipped.
Paced: YouTube throttles subtitle requests (HTTP 429), so this runs a few at a time
with backoff instead of a wide parallel burst.

Usage:
    python3 scripts/fetch_transcripts.py               # all missing
    python3 scripts/fetch_transcripts.py --limit 10
    python3 scripts/fetch_transcripts.py --retry-failed
"""

import argparse
import json
import subprocess
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA = PROJECT_ROOT / "data"
RAW = DATA / "transcripts" / "raw"
STATUS = DATA / "transcripts" / "status.json"

LANGS = "en-orig,en,hi"


def videos():
    return json.loads((DATA / "videos_enriched.json").read_text(encoding="utf-8"))["videos"]


def existing(vid):
    return list(RAW.glob(f"{vid}.*.json3"))


def fetch(vid, lang_spec=LANGS, retries=4):
    url = f"https://www.youtube.com/watch?v={vid}"
    for attempt in range(retries):
        proc = subprocess.run(
            ["yt-dlp", "--no-warnings", "--skip-download", "--write-auto-subs",
             "--sub-langs", lang_spec, "--sub-format", "json3",
             "-o", str(RAW / "%(id)s.%(ext)s"), url],
            capture_output=True, text=True, timeout=180,
        )
        if proc.returncode == 0 or existing(vid):
            return "ok"
        err = (proc.stderr or "")[-400:]
        if "429" in err:
            # YouTube throttles the caption endpoint hard; back off for minutes, not seconds.
            time.sleep(20 * (attempt + 1))
            continue
        if "There are no subtitles" in err or "no subtitles for the requested languages" in err:
            return "none"
        if "Private video" in err or "unavailable" in err.lower():
            return "unavailable"
        time.sleep(2 * (attempt + 1))
    return "failed"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--retry-failed", action="store_true")
    args = ap.parse_args()

    RAW.mkdir(parents=True, exist_ok=True)
    status = json.loads(STATUS.read_text(encoding="utf-8")) if STATUS.exists() else {}

    todo = []
    for v in videos():
        vid = v["id"]
        if existing(vid):
            continue
        if not args.retry_failed and status.get(vid) in ("none", "unavailable"):
            continue
        todo.append(vid)
    if args.limit:
        todo = todo[: args.limit]

    print(f"{len(todo)} to fetch ({len(status)} already classified, {len(list(RAW.glob('*.json3')))} files on disk)")

    done = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(fetch, vid): vid for vid in todo}
        for fut in as_completed(futures):
            vid = futures[fut]
            res = fut.result()
            status[vid] = res
            done += 1
            if res != "ok":
                print(f"  {vid}: {res}")
            if done % 20 == 0:
                STATUS.write_text(json.dumps(status, indent=1), encoding="utf-8")
                print(f"  {done}/{len(todo)}")

    STATUS.write_text(json.dumps(status, indent=1), encoding="utf-8")
    ok = sum(1 for f in RAW.glob("*.json3")) // 1
    print(f"Done. files={len(list(RAW.glob('*.json3')))} ok={sum(1 for v in status.values() if v=='ok')} none={sum(1 for v in status.values() if v=='none')} failed={sum(1 for v in status.values() if v=='failed')}")


if __name__ == "__main__":
    main()
