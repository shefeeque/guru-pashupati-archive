#!/usr/bin/env python3
"""
Fetch per-video metadata (upload date, views, likes, description, tags)
for every video in data/channel_videos_raw.json.

Results are cached one JSON file per video under data/metadata_cache/<video_id>.json
so the job is resumable and never re-fetches a video that already succeeded.

Usage:
    python scripts/fetch_metadata.py            # fetch everything missing
    python scripts/fetch_metadata.py --limit 20 # small batch
    python scripts/fetch_metadata.py --workers 6
"""

import argparse
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
CACHE_DIR = DATA_DIR / "metadata_cache"
RAW_FILE = DATA_DIR / "channel_videos_raw.json"


def load_json_tolerant(path: Path):
    """yt-dlp writes warnings to stdout, so strip anything before the first '{'."""
    text = path.read_text(encoding="utf-8", errors="replace")
    start = text.find("{")
    if start < 0:
        raise ValueError(f"No JSON object found in {path}")
    return json.loads(text[start:])


def channel_video_ids():
    data = load_json_tolerant(RAW_FILE)
    ids = [e["id"] for e in data.get("entries", []) if e.get("id")]
    # de-duplicate, preserve order
    seen, out = set(), []
    for i in ids:
        if i not in seen:
            seen.add(i)
            out.append(i)
    return out


def fetch_one(video_id: str, retries: int = 2) -> dict | None:
    url = f"https://www.youtube.com/watch?v={video_id}"
    last_err = None
    for attempt in range(retries + 1):
        try:
            proc = subprocess.run(
                ["yt-dlp", "--no-warnings", "-J", "--no-download", url],
                capture_output=True, text=True, timeout=120,
            )
            if proc.returncode != 0:
                last_err = (proc.stderr or "").strip().splitlines()[-1:] or ["yt-dlp failed"]
                raise RuntimeError(last_err)
            text = proc.stdout
            start = text.find("{")
            if start < 0:
                raise RuntimeError("no JSON in output")
            raw = json.loads(text[start:])
            return {
                "id": video_id,
                "title": raw.get("title"),
                "upload_date": raw.get("upload_date"),
                "timestamp": raw.get("timestamp"),
                "view_count": raw.get("view_count"),
                "like_count": raw.get("like_count"),
                "comment_count": raw.get("comment_count"),
                "duration": raw.get("duration"),
                "description": raw.get("description") or "",
                "tags": raw.get("tags") or [],
                "categories": raw.get("categories") or [],
                "thumbnail": raw.get("thumbnail"),
                "channel": raw.get("channel"),
                "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            }
        except Exception as e:
            last_err = e
            if attempt < retries:
                time.sleep(2 * (attempt + 1))
    print(f"  FAIL {video_id}: {last_err}")
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    ids = channel_video_ids()
    todo = [i for i in ids if not (CACHE_DIR / f"{i}.json").exists()]
    if args.limit:
        todo = todo[: args.limit]
    print(f"{len(ids)} videos total, {len(ids) - len(todo)} cached, {len(todo)} to fetch")

    ok = failed = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(fetch_one, vid): vid for vid in todo}
        for n, fut in enumerate(as_completed(futures), 1):
            vid = futures[fut]
            data = fut.result()
            if data:
                (CACHE_DIR / f"{vid}.json").write_text(
                    json.dumps(data, ensure_ascii=False), encoding="utf-8"
                )
                ok += 1
            else:
                failed += 1
            if n % 20 == 0 or n == len(todo):
                print(f"  {n}/{len(todo)}  ok={ok} failed={failed}")

    print(f"Done. ok={ok} failed={failed}. Cache: {CACHE_DIR}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
