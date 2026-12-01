#!/usr/bin/env python3
"""
Guru Pashupati YouTube ingestion (channel + playlists) via yt-dlp.

Writes clean JSON — yt-dlp bumpers/warnings on stdout are stripped before parsing,
which is what corrupted the earlier raw dumps.

    data/channel_videos_raw.json   id, title, duration, thumbnails, channel stats
    data/playlists.json            playlist id, title, url

Usage:
    python scripts/ingest_youtube.py            # channel videos only
    python scripts/ingest_youtube.py --playlists # also refresh playlist list
"""

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)

CHANNEL_HANDLE = "@gurupashupati"
CHANNEL_ID = "UCnB493fAJ45tqTfhzdVq8Lg"


def run_youtube_json(url: str) -> dict:
    """Run yt-dlp -J and parse the JSON payload, ignoring any preamble."""
    try:
        proc = subprocess.run(
            ["yt-dlp", "--no-warnings", "--flat-playlist", "-J", url],
            capture_output=True, text=True, timeout=600,
        )
    except subprocess.TimeoutExpired:
        raise SystemExit(f"yt-dlp timed out on {url}")
    if proc.returncode != 0:
        raise SystemExit(f"yt-dlp failed on {url}:\n{proc.stderr[-800:]}")
    text = proc.stdout
    start = text.find("{")
    if start < 0:
        raise SystemExit(f"yt-dlp produced no JSON for {url}:\n{text[:400]}")
    return json.loads(text[start:])


def ingest_videos() -> int:
    print("Fetching channel videos...")
    data = run_youtube_json(f"https://www.youtube.com/{CHANNEL_HANDLE}/videos")
    entries = [e for e in (data.get("entries") or []) if e.get("id")]
    payload = {
        "channel": data.get("channel") or data.get("uploader"),
        "channel_id": data.get("channel_id") or CHANNEL_ID,
        "channel_follower_count": data.get("channel_follower_count"),
        "extracted_at": datetime.now().isoformat(),
        "total_videos": len(entries),
        "entries": [
            {
                "id": e["id"],
                "title": e.get("title"),
                "duration": e.get("duration"),
                "thumbnails": (e.get("thumbnails") or [])[-1:],
                "url": e.get("url") or f"https://www.youtube.com/watch?v={e['id']}",
            }
            for e in entries
        ],
    }
    out = DATA_DIR / "channel_videos_raw.json"
    out.write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(entries)} videos to {out}")
    return len(entries)


def ingest_playlists() -> int:
    print("Fetching playlists...")
    data = run_youtube_json(f"https://www.youtube.com/{CHANNEL_HANDLE}/playlists")
    entries = data.get("entries") or []
    playlists = [
        {
            "id": e.get("id"),
            "title": e.get("title"),
            "video_count": e.get("playlist_count"),
            "url": f"https://www.youtube.com/playlist?list={e.get('id')}",
            "source": "Official",
        }
        for e in entries
        if e.get("id")
    ]
    payload = {
        "channel": "Guru Pashupati",
        "extracted_at": datetime.now().isoformat(),
        "total_playlists": len(playlists),
        "playlists": playlists,
    }
    out = DATA_DIR / "playlists.json"
    out.write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(playlists)} playlists to {out}")
    return len(playlists)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--playlists", action="store_true", help="also refresh the playlist index")
    args = ap.parse_args()

    print("=== Guru Pashupati YouTube ingestion ===")
    n = ingest_videos()
    if args.playlists:
        p = ingest_playlists()
        print(f"playlists: {p}")
    print(f"\nDone: {n} videos. Next: python scripts/fetch_metadata.py && python scripts/build_dataset.py")


if __name__ == "__main__":
    sys.exit(main())
