#!/usr/bin/env python3
"""
Mirror the archive into ClickUp (one-way: dataset -> tasks).

Each video becomes one task in the configured list, with metadata written into
custom fields in a single PUT per task (ClickUp accepts a custom_fields array, so
this stays inside the 100 req/min limit).

Idempotent: tasks are matched by the "Official Video ID" field, and the mapping is
persisted to data/clickup_task_map.json.

Usage:
    python3 scripts/sync_to_clickup.py --dry-run
    python3 scripts/sync_to_clickup.py
    python3 scripts/sync_to_clickup.py --limit 20

Credentials come from .env: CLICKUP_API_TOKEN, CLICKUP_LIST_ID.
"""

import argparse
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
TASK_MAP_FILE = DATA_DIR / "clickup_task_map.json"
API = "https://api.clickup.com/api/v2"


def load_env():
    env = {}
    env_file = PROJECT_ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    # real environment wins
    for k in ("CLICKUP_API_TOKEN", "CLICKUP_LIST_ID"):
        if os.getenv(k):
            env[k] = os.environ[k]
    return env


ENV = load_env()
TOKEN = ENV.get("CLICKUP_API_TOKEN", "")
LIST_ID = ENV.get("CLICKUP_LIST_ID", "")
SLEEP = 0.7  # seconds between writes -> ~85 req/min

# Canonical field ids for the "All Videos" list.
# Two duplicate fields exist for Playlist and Categories (from an earlier setup run);
# these point at the copies that actually have options. Anything wrong here can be
# overridden with CLICKUP_FIELD_* env vars.
FIELD_IDS = {
    "youtube_url": "b2b31b91-9ba9-46a8-b944-70981326d5a0",
    "official_video_id": "72caaf26-36c6-4442-a958-8fc0f2d9a1ab",
    "upload_date": "efde7d13-36b8-4c9c-942c-c1d85d9b24df",
    "view_count": "67db12bc-2bd6-4197-b094-2e9541ceaee6",
    "duration_min": "19de5908-1384-4456-98c0-fcde1d9d35ac",
    "language": "c5ee430b-c286-416f-ae20-8f1d0cac78de",
    "source": "066c6621-9a43-4679-a68e-2043e4c3f32d",
    "categories": "c887a911-00f6-4678-8610-f364c5b81f2f",
    "playlist": "5f30e6cf-4e01-4270-89de-9cc8bacd735c",
    "curation_status": "93810147-b0c7-4384-9979-f42db1b3eb45",
    "notes": "4e52c55a-f9df-433f-8344-28d0544547bd",
}

STATUS_DONE = "4c8202f1-0325-4e88-b1ed-fbe8f612c2c8"
SOURCE_OFFICIAL = "731f0161-d295-4138-ad03-fb7b6b813230"


def api(method, path, payload=None, params=None):
    url = API + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    body = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        url, data=body, method=method,
        headers={"Authorization": TOKEN, "Content-Type": "application/json"},
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                raw = r.read()
                remaining = r.headers.get("X-RateLimit-Remaining")
                if remaining and int(remaining) < 5:
                    time.sleep(3)
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = int(e.headers.get("Retry-After", 10))
                print(f"  rate limited, sleeping {wait}s")
                time.sleep(wait)
                continue
            detail = e.read()[:300].decode(errors="replace")
            raise RuntimeError(f"{method} {path} -> {e.code}: {detail}")
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))
    return {}


def fetch_fields():
    """Map field_id -> {label: value}.

    ClickUp quirk: drop_down fields are written with the option's *orderindex*
    (integer), while labels fields take option *ids* (UUIDs). Sending a UUID to a
    dropdown silently no-ops, which is how the first pass left Language/Source empty.
    """
    fields = api("GET", f"/list/{LIST_ID}/field").get("fields", [])
    out = {}
    for f in fields:
        if f["id"] not in FIELD_IDS.values():
            continue
        is_dropdown = f.get("type") == "drop_down"
        out[f["id"]] = {
            (o.get("label") or o.get("name", "")).lower().strip():
                (o.get("orderindex") if is_dropdown else o["id"])
            for o in (f.get("type_config") or {}).get("options", [])
        }
    return out


def date_ms(iso_date):
    if not iso_date:
        return None
    dt = datetime.strptime(iso_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    return int(dt.timestamp() * 1000)


def build_fields(video, options):
    out = [
        {"id": FIELD_IDS["youtube_url"], "value": video["url"]},
        {"id": FIELD_IDS["official_video_id"], "value": video["id"]},
        {"id": FIELD_IDS["source"], "value": options.get(FIELD_IDS["source"], {}).get("official", 0)},
    ]
    # Curation Status is deliberately never written: it is the one field that
    # records human progress and must not be reset by a data refresh.
    if video.get("upload_date"):
        out.append({"id": FIELD_IDS["upload_date"], "value": date_ms(video["upload_date"])})
    if video.get("view_count") is not None:
        out.append({"id": FIELD_IDS["view_count"], "value": video["view_count"]})
    if video.get("duration_seconds"):
        out.append({"id": FIELD_IDS["duration_min"], "value": max(1, round(video["duration_seconds"] / 60))})
    lang_val = options.get(FIELD_IDS["language"], {}).get((video.get("language") or "").lower())
    if lang_val is not None:
        out.append({"id": FIELD_IDS["language"], "value": lang_val})

    cat_opts = options.get(FIELD_IDS["categories"], {})
    cat_ids = [cat_opts[c.lower()] for c in video.get("categories", []) if c.lower() in cat_opts]
    if cat_ids:
        out.append({"id": FIELD_IDS["categories"], "value": cat_ids})

    pl_opts = options.get(FIELD_IDS["playlist"], {})
    pl_ids = [pl_opts[p.lower()] for p in video.get("playlists", []) if p.lower() in pl_opts]
    if pl_ids:
        out.append({"id": FIELD_IDS["playlist"], "value": pl_ids})

    note_bits = []
    if video.get("description"):
        note_bits.append(video["description"][:250])
    if video.get("playlists"):
        note_bits.append("Playlists: " + ", ".join(video["playlists"]))
    if note_bits:
        out.append({"id": FIELD_IDS["notes"], "value": "\n\n".join(note_bits)})
    return out


def build_description(video):
    parts = [
        f"YouTube: {video['url']}",
        f"Published: {video.get('upload_date') or 'unknown'}",
        f"Views: {video.get('view_count', 'unknown'):,}" if video.get("view_count") is not None else "Views: unknown",
        f"Duration: {video.get('duration_string') or 'unknown'}",
        f"Language: {video.get('language')}",
        f"Categories: {', '.join(video.get('categories', []))}",
    ]
    if video.get("playlists"):
        parts.append("Playlists: " + ", ".join(video["playlists"]))
    return "\n".join(parts)


def load_videos():
    data = json.loads((DATA_DIR / "videos_enriched.json").read_text(encoding="utf-8"))
    return [v for v in data["videos"] if v.get("availability", "public") == "public"]


def load_map():
    if TASK_MAP_FILE.exists():
        return json.loads(TASK_MAP_FILE.read_text(encoding="utf-8"))
    return {}


def fetch_existing_tasks():
    """All tasks in the list, mapped by Official Video ID field value."""
    by_video, page = {}, 0
    while True:
        data = api("GET", f"/list/{LIST_ID}/task",
                   params={"page": page, "subtasks": "false", "include_closed": "true"})
        tasks = data.get("tasks", [])
        for t in tasks:
            for cf in t.get("custom_fields", []):
                if cf.get("id") == FIELD_IDS["official_video_id"] and cf.get("value"):
                    by_video[str(cf["value"])] = t["id"]
        if len(tasks) < 100:
            break
        page += 1
    return by_video


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    if not TOKEN or not LIST_ID:
        raise SystemExit("CLICKUP_API_TOKEN and CLICKUP_LIST_ID are required in .env")

    videos = load_videos()
    if args.limit:
        videos = videos[: args.limit]
    options = fetch_fields()
    existing = fetch_existing_tasks()
    task_map = load_map()
    print(f"{len(videos)} videos | {len(existing)} tasks already in ClickUp")

    # ClickUp plans cap "custom field usages" per workspace. Once the cap is hit,
    # PUT /task accepts custom_fields and returns 200 while writing nothing, so verify
    # the first real write by reading it back and stop if the fields did not land.
    verified = False

    created = updated = failed = 0
    for n, video in enumerate(videos, 1):
        vid = video["id"]
        fields = build_fields(video, options)
        payload = {
            "name": video["title"][:250],
            "description": build_description(video),
            "custom_fields": fields,
        }
        task_id = task_map.get(vid) or existing.get(vid)

        if args.dry_run:
            print(f"[dry] {'update' if task_id else 'create'} {vid} {video['title'][:50]} ({len(fields)} fields)")
            continue

        try:
            if task_id:
                api("PUT", f"/task/{task_id}", payload)
                updated += 1
            else:
                res = api("POST", f"/list/{LIST_ID}/task", payload)
                task_id = res.get("id")
                created += 1
            task_map[vid] = task_id

            if not verified and n == 1:
                check = api("GET", f"/task/{task_id}")
                landed = [
                    cf for cf in check.get("custom_fields", [])
                    if cf.get("id") == FIELD_IDS["view_count"] and cf.get("value") not in (None, "", 0)
                ]
                if not landed:
                    raise SystemExit(
                        "Custom fields are NOT being written (ClickUp returned success but the "
                        "task has no values).\nThis is usually 'Custom field usages exceeded for "
                        "your plan' (ECODE FIELD_033).\nUpgrade the workspace, or treat the local "
                        "dataset + site as source of truth and re-run this sync when the quota resets."
                    )
                verified = True
        except Exception as e:
            failed += 1
            print(f"  FAIL {vid}: {e}")

        if n % 25 == 0:
            TASK_MAP_FILE.write_text(json.dumps(task_map, indent=1), encoding="utf-8")
            print(f"  {n}/{len(videos)}  created={created} updated={updated} failed={failed}")
        time.sleep(SLEEP)

    TASK_MAP_FILE.write_text(json.dumps(task_map, indent=1), encoding="utf-8")
    print(f"\nDone. created={created} updated={updated} failed={failed} mapped={len(task_map)}")


if __name__ == "__main__":
    main()
