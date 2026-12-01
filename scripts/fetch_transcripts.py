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

# YouTube serves the *original* caption track freely, but requests for translated
# tracks (e.g. "en" on a Hindi talk) answer HTTP 429. So each language is requested
# on its own and a 429 just moves on to the next candidate.
LANG_ORDER = ["en-orig", "hi-orig", "hi", "en"]


def videos():
    return json.loads((DATA / "videos_enriched.json").read_text(encoding="utf-8"))["videos"]


def existing(vid):
    return list(RAW.glob(f"{vid}.*.json3"))


def fetch_one(vid, lang):
    """One caption track. Returns ok | none | throttled | unavailable | error."""
    url = f"https://www.youtube.com/watch?v={vid}"
    proc = subprocess.run(
        ["yt-dlp", "--no-warnings", "--skip-download", "--write-auto-subs",
         "--sub-langs", lang, "--sub-format", "json3",
         "-o", str(RAW / "%(id)s.%(ext)s"), url],
        capture_output=True, text=True, timeout=180,
    )
    if existing(vid):
        return "ok"
    err = (proc.stderr or "")
    if "429" in err:
        return "throttled"
    if "no subtitles" in err.lower():
        return "none"
    if "Private video" in err or "unavailable" in err.lower():
        return "unavailable"
    return "error"


def fetch(vid, language="English"):
    order = ["hi-orig", "hi", "en-orig", "en"] if language == "Hindi" else LANG_ORDER
    results = []
    for lang in order:
        res = fetch_one(vid, lang)
        results.append(res)
        if res == "ok":
            return "ok"
        if res == "unavailable":
            return res
    if results and all(r == "throttled" for r in results):
        time.sleep(30)
        return "ok" if fetch_one(vid, order[0]) == "ok" else "failed"
    return "none" if ("none" in results and "throttled" not in results) else "failed"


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
        todo.append((vid, v.get("language", "English")))
    if args.limit:
        todo = todo[: args.limit]

    print(f"{len(todo)} to fetch ({len(status)} already classified, {len(list(RAW.glob('*.json3')))} files on disk)")

    done = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(fetch, vid, lang): vid for vid, lang in todo}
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
