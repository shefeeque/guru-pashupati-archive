#!/usr/bin/env python3
"""
ClickUp One-Way Sync Script for Guru Pashupati YouTube Repository

Phase 1 deliverable: Sync local enriched videos → ClickUp tasks.

Features:
- Idempotent sync using local task map + "Official Video ID" custom field
- Discovers custom fields from the target List
- Creates tasks with rich metadata + sets custom fields
- Basic rate-limit respect (100 req/min guideline)
- Dry-run support
- Progress logging

Prerequisites:
1. Run `python scripts/setup_clickup.py` and follow instructions
2. Create recommended Custom Fields in the ClickUp List UI
3. Put IDs in .env:
   CLICKUP_API_TOKEN=...
   CLICKUP_LIST_ID=...
   (Optional) CLICKUP_FIELD_...= for explicit mapping

Usage:
    python scripts/sync_to_clickup.py [--dry-run] [--limit 50] [--verbose]
    python scripts/sync_to_clickup.py --update-existing

After first sync, the local data/clickup_task_map.json will track video_id → task_id
"""

import os
import json
import time
import argparse
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime

import requests
from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
TASK_MAP_FILE = DATA_DIR / "clickup_task_map.json"


def format_date_for_clickup(date_val):
    """Convert YYYYMMDD or ISO to ClickUp friendly (ms epoch or ISO string)."""
    if not date_val:
        return None
    s = str(date_val).strip()
    if len(s) == 8 and s.isdigit():  # YYYYMMDD
        try:
            from datetime import datetime
            dt = datetime.strptime(s, "%Y%m%d")
            return int(dt.timestamp() * 1000)
        except:
            return s
    return s

CLICKUP_API_BASE = "https://api.clickup.com/api/v2"
TOKEN = os.getenv("CLICKUP_API_TOKEN", "")
LIST_ID = os.getenv("CLICKUP_LIST_ID", "")

HEADERS = {
    "Authorization": TOKEN,
    "Content-Type": "application/json",
}

# Optional explicit field ID overrides (recommended after first discovery)
FIELD_MAP = {
    "youtube_url": os.getenv("CLICKUP_FIELD_YOUTUBE_URL", ""),
    "official_video_id": os.getenv("CLICKUP_FIELD_OFFICIAL_VIDEO_ID", ""),
    "upload_date": os.getenv("CLICKUP_FIELD_UPLOAD_DATE", ""),
    "view_count": os.getenv("CLICKUP_FIELD_VIEW_COUNT", ""),
    "duration_min": os.getenv("CLICKUP_FIELD_DURATION_MIN", ""),
    "language": os.getenv("CLICKUP_FIELD_LANGUAGE", ""),
    "source": os.getenv("CLICKUP_FIELD_SOURCE", ""),
    "categories": os.getenv("CLICKUP_FIELD_CATEGORIES", ""),
    "playlist": os.getenv("CLICKUP_FIELD_PLAYLIST", ""),
    "has_transcript": os.getenv("CLICKUP_FIELD_HAS_TRANSCRIPT", ""),
    "curation_status": os.getenv("CLICKUP_FIELD_CURATION_STATUS", ""),
    "notes": os.getenv("CLICKUP_FIELD_NOTES", ""),
}

RATE_LIMIT_SLEEP = 0.7  # ~85-90 requests per minute safe margin

def api_request(method: str, path: str, **kwargs) -> Dict[str, Any]:
    """Wrapper with basic rate limit handling and error reporting."""
    url = f"{CLICKUP_API_BASE}{path}"
    resp = requests.request(method, url, headers=HEADERS, timeout=30, **kwargs)
    
    if resp.status_code == 429:
        retry_after = int(resp.headers.get("Retry-After", 5))
        print(f"Rate limited. Sleeping {retry_after}s...")
        time.sleep(retry_after)
        return api_request(method, path, **kwargs)
    
    if resp.status_code >= 400:
        print(f"API {method} {path} failed [{resp.status_code}]: {resp.text[:300]}")
        resp.raise_for_status()
    
    # Respect rate limit headers if present
    remaining = resp.headers.get("X-RateLimit-Remaining")
    if remaining and int(remaining) < 10:
        time.sleep(2)
    
    return resp.json() if resp.content else {}

def get_list_fields(list_id: str) -> Dict[str, Dict[str, Any]]:
    """Fetch custom fields for the list and return name_lower -> field_info map."""
    try:
        data = api_request("GET", f"/list/{list_id}/field")
        fields = data.get("fields", [])
        field_map = {}
        for f in fields:
            name = f.get("name", "").lower().strip()
            opts = {}
            for o in f.get("type_config", {}).get("options", []):
                key = (o.get("label") or o.get("name", "")).lower().strip()
                if key:
                    opts[key] = o.get("id")
            field_map[name] = {
                "id": f.get("id"),
                "type": f.get("type"),
                "type_config": f.get("type_config", {}),
                "options": opts,  # lower name -> option uuid
            }
        print(f"Discovered {len(field_map)} custom fields on list.")
        return field_map
    except Exception as e:
        print(f"Warning: Could not fetch list fields: {e}")
        return {}

def load_videos() -> List[Dict[str, Any]]:
    enriched = DATA_DIR / "videos_enriched.json"
    if not enriched.exists():
        # fallback
        enriched = DATA_DIR / "videos.json"
    with open(enriched, encoding="utf-8") as f:
        data = json.load(f)
    videos = data.get("videos", data) if isinstance(data, dict) else data
    print(f"Loaded {len(videos)} videos from {enriched.name}")
    return videos

def load_task_map() -> Dict[str, str]:
    if TASK_MAP_FILE.exists():
        with open(TASK_MAP_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_task_map(task_map: Dict[str, str]):
    TASK_MAP_FILE.parent.mkdir(exist_ok=True)
    with open(TASK_MAP_FILE, "w", encoding="utf-8") as f:
        json.dump(task_map, f, indent=2)
    print(f"Saved task map ({len(task_map)} entries) to {TASK_MAP_FILE}")

def find_existing_task_by_video_id(list_id: str, video_id: str, field_id: Optional[str]) -> Optional[str]:
    """Try to find a task using custom field filter if we have the Official Video ID field."""
    if not field_id:
        return None
    try:
        params = {
            "custom_fields": json.dumps([
                {"field_id": field_id, "operator": "=", "value": video_id}
            ])
        }
        data = api_request("GET", f"/list/{list_id}/task", params=params)
        tasks = data.get("tasks", [])
        if tasks:
            return tasks[0]["id"]
    except Exception as e:
        print(f"  Search by custom field failed for {video_id}: {e}")
    return None

def create_task(list_id: str, video: Dict[str, Any], field_map: Dict[str, Dict]) -> Optional[str]:
    """Create a new ClickUp task from a video record."""
    title = video.get("title", "Untitled")[:250]  # ClickUp limit safety
    video_id = video.get("id", "")
    url = video.get("url", f"https://www.youtube.com/watch?v={video_id}")
    
    # Build description
    desc_parts = [
        f"**YouTube:** {url}",
        f"**Duration:** {video.get('duration', 'N/A')}",
        f"**Language:** {video.get('language', 'Unknown')}",
        f"**Categories:** {', '.join(video.get('categories', []))}",
    ]
    if video.get("playlists"):
        desc_parts.append(f"**Playlists:** {', '.join(video.get('playlists', []))}")
    if video.get("description"):
        desc_parts.append("\n" + video["description"][:400])
    
    description = "\n".join(desc_parts)
    
    payload = {
        "name": title,
        "description": description,
        "tags": ["guru-pashupati", "youtube", video.get("language", "english").lower()] + [c.lower().replace(" ", "-") for c in video.get("categories", [])[:3]],
        "status": "to do",
    }
    
    # Attach custom fields at creation time when we know the IDs
    custom_fields_payload = []
    for key, env_key in [
        ("youtube_url", "youtube_url"),
        ("official_video_id", "official_video_id"),
    ]:
        fid = FIELD_MAP.get(key) or (field_map.get(key, {}).get("id") if key in field_map else None)
        if fid and key == "youtube_url":
            custom_fields_payload.append({"id": fid, "value": url})
        if fid and key == "official_video_id":
            custom_fields_payload.append({"id": fid, "value": video_id})
    
    if custom_fields_payload:
        payload["custom_fields"] = custom_fields_payload
    
    try:
        result = api_request("POST", f"/list/{list_id}/task", json=payload)
        task_id = result.get("id")
        print(f"  ✓ Created task {task_id} for: {title[:60]}...")
        time.sleep(RATE_LIMIT_SLEEP)
        return task_id
    except Exception as e:
        print(f"  ✗ Failed to create task for {video_id}: {e}")
        time.sleep(1)
        return None

def set_custom_field(task_id: str, field_id: str, value: Any, fld_info: dict = None):
    """Set a single custom field value on a task. Handles dropdown/labels using option IDs."""
    if not field_id or value is None:
        return
    try:
        ftype = (fld_info or {}).get("type", "")
        options = (fld_info or {}).get("options", {})

        if ftype == "drop_down":
            # value is name, find option id
            key = str(value).lower().strip()
            opt_id = options.get(key)
            if opt_id:
                payload = {"value": opt_id}
            else:
                # fallback try name? but usually needs id
                payload = {"value": value}
        elif ftype == "labels":
            # value can be string or list; turn into list of option ids
            if isinstance(value, str):
                vals = [v.strip().lower() for v in value.split(",") if v.strip()]
            elif isinstance(value, (list, tuple)):
                vals = [str(v).lower().strip() for v in value if v]
            else:
                vals = [str(value).lower().strip()]
            ids = [options.get(v) for v in vals if options.get(v)]
            if ids:
                payload = {"value": ids}
            else:
                payload = {"value": []}
        elif ftype == "checkbox":
            payload = {"value": bool(value)}
        elif ftype == "number":
            try:
                payload = {"value": int(float(value))}
            except:
                payload = {"value": value}
        elif ftype == "date":
            # pass as string or assume already ms; ClickUp accepts ISO or timestamp
            payload = {"value": value}
        else:
            payload = {"value": value}

        api_request("POST", f"/task/{task_id}/field/{field_id}", json=payload)
        time.sleep(RATE_LIMIT_SLEEP * 0.6)
    except Exception as e:
        # Non-fatal for most fields
        print(f"    Field set note for {field_id}: {str(e)[:80]}")
        pass

def update_task_fields(task_id: str, video: Dict[str, Any], field_map: Dict[str, Dict]):
    """Update only core identifier fields to avoid plan limits. Other metadata stays in task description."""
    updates = []
    
    # Only set the two critical fields used for matching and linking
    core_map = {
        "youtube url": video.get("url"),
        "official video id": video.get("id"),
    }
    
    for fname_lower, value in core_map.items():
        if value is None:
            continue
        fid = FIELD_MAP.get(fname_lower.replace(" ", "_").replace("/", "_").replace("(", "").replace(")", "").strip())
        if not fid:
            fld_info = field_map.get(fname_lower)
            if not fld_info:
                for k, info in field_map.items():
                    if fname_lower in k or k in fname_lower:
                        fld_info = info
                        break
            if fld_info:
                fid = fld_info.get("id")
        
        if fid:
            fld_info = field_map.get(fname_lower, {})
            set_custom_field(task_id, fid, value, fld_info)
            updates.append(fname_lower)
    
    if updates:
        print(f"    Core fields updated: {', '.join(updates)}")
    # Rich data is already in the task description from creation. Skip to respect plan limits. 

def sync_video(video: Dict[str, Any], list_id: str, field_map: Dict[str, Dict], task_map: Dict[str, str], dry_run: bool = False, verbose: bool = False) -> bool:
    vid = video.get("id")
    title = video.get("title", "")[:70]
    
    if not vid:
        return False
    
    existing_task = task_map.get(vid)
    
    # Try to locate via custom field if we don't have local map entry
    if not existing_task:
        vid_field = FIELD_MAP.get("official_video_id") or field_map.get("official video id", {}).get("id")
        existing_task = find_existing_task_by_video_id(list_id, vid, vid_field)
    
    if existing_task:
        task_map[vid] = existing_task
        if verbose:
            print(f"  Found existing task {existing_task} for {vid}")
        # Optionally update fields
        if not dry_run:
            update_task_fields(existing_task, video, field_map)
        return True
    
    if dry_run:
        print(f"[DRY-RUN] Would create task for: {title}")
        return True
    
    task_id = create_task(list_id, video, field_map)
    if task_id:
        task_map[vid] = task_id
        # Set additional fields after creation
        time.sleep(0.3)
        update_task_fields(task_id, video, field_map)
        return True
    return False

def main():
    parser = argparse.ArgumentParser(description="Sync Guru Pashupati videos to ClickUp")
    parser.add_argument("--dry-run", action="store_true", help="Preview without making changes")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of videos to process")
    parser.add_argument("--verbose", "-v", action="store_true")
    parser.add_argument("--update-existing", action="store_true", help="Force field updates even on known tasks")
    args = parser.parse_args()
    
    if not TOKEN:
        print("ERROR: CLICKUP_API_TOKEN is required. Set it in .env")
        return
    if not LIST_ID:
        print("ERROR: CLICKUP_LIST_ID is required. Run setup_clickup.py or set it in .env")
        return
    
    print("=== Guru Pashupati → ClickUp Sync ===")
    print(f"Target List: {LIST_ID}")
    print(f"Dry run: {args.dry_run}")
    
    videos = load_videos()
    if args.limit:
        videos = videos[:args.limit]
        print(f"Limited to first {args.limit} videos")
    
    field_map = get_list_fields(LIST_ID)
    
    task_map = load_task_map()
    created = 0
    updated = 0
    skipped = 0
    
    for i, video in enumerate(videos):
        vid = video.get("id")
        if not vid:
            continue
        
        if task_map.get(vid) and not args.update_existing:
            skipped += 1
            if args.verbose:
                print(f"[{i+1}/{len(videos)}] Skipping (already mapped): {video.get('title', '')[:50]}")
            continue
        
        success = sync_video(video, LIST_ID, field_map, task_map, dry_run=args.dry_run, verbose=args.verbose)
        if success:
            if task_map.get(vid):
                if vid in task_map and not args.dry_run:
                    created += 1 if "new" in str(task_map.get(vid)) else 0  # rough
            if not args.dry_run:
                created += 1  # simplified count
        else:
            skipped += 1
        
        if (i + 1) % 20 == 0:
            print(f"Progress: {i+1}/{len(videos)}  |  Mapped so far: {len(task_map)}")
            save_task_map(task_map)  # periodic save
    
    save_task_map(task_map)
    
    print(f"\n=== Sync Complete ===")
    print(f"Processed: {len(videos)}")
    print(f"New/Updated tasks: ~{created} (see task map for exact)")
    print(f"Skipped (already synced): {skipped}")
    print(f"Total tracked in map: {len(task_map)}")
    if args.dry_run:
        print("This was a dry run — no changes made to ClickUp.")
    else:
        print(f"Task map saved. Re-run without --dry-run to continue or use --update-existing for refreshes.")

if __name__ == "__main__":
    main()