#!/usr/bin/env python3
"""
ClickUp Bootstrap / Setup Script for Guru Pashupati YouTube Repo

Phase 1 goal: Help set up the recommended hierarchy and custom fields.

Usage:
  1. Copy .env.example to .env and fill CLICKUP_API_TOKEN
  2. python scripts/setup_clickup.py
  3. Follow prompts / copy the IDs it prints into your .env
  4. (Optional) Let it attempt to create Space / Folder / List
  5. Manually or via script: add the recommended Custom Fields to the List in ClickUp UI
     (then re-run to discover their field_ids)

After setup, use `python scripts/sync_to_clickup.py`
"""

import os
import json
import time
from pathlib import Path
from typing import Optional, Dict, Any, List

import requests
from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

CLICKUP_API_BASE = "https://api.clickup.com/api/v2"
HEADERS = {
    "Authorization": os.getenv("CLICKUP_API_TOKEN", ""),
    "Content-Type": "application/json",
}

def api_get(path: str, params: Optional[Dict] = None) -> Dict[str, Any]:
    url = f"{CLICKUP_API_BASE}{path}"
    resp = requests.get(url, headers=HEADERS, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()

def api_post(path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    url = f"{CLICKUP_API_BASE}{path}"
    resp = requests.post(url, headers=HEADERS, json=payload, timeout=30)
    if resp.status_code >= 400:
        print(f"POST {path} failed: {resp.status_code} {resp.text}")
    resp.raise_for_status()
    return resp.json()

def get_teams() -> List[Dict]:
    data = api_get("/team")
    return data.get("teams", [])

def list_spaces(team_id: str) -> List[Dict]:
    data = api_get(f"/team/{team_id}/space")
    return data.get("spaces", [])

def list_folders(space_id: str) -> List[Dict]:
    try:
        data = api_get(f"/space/{space_id}/folder")
        return data.get("folders", [])
    except:
        return []

def list_lists(folder_id: str) -> List[Dict]:
    try:
        data = api_get(f"/folder/{folder_id}/list")
        return data.get("lists", [])
    except:
        return []

def create_space(team_id: str, name: str = "Guru Pashupati Archive") -> Dict:
    payload = {
        "name": name,
        "multiple_assignees": True,
        "features": {"due_dates": {"enabled": True}, "time_tracking": {"enabled": False}}
    }
    return api_post(f"/team/{team_id}/space", payload)

def create_folder(space_id: str, name: str = "YouTube Repository") -> Dict:
    return api_post(f"/space/{space_id}/folder", {"name": name})

def create_list(folder_id: str, name: str = "All Videos") -> Dict:
    payload = {
        "name": name,
        "content": "Master list of all Guru Pashupati YouTube videos. Synced from local repo.",
        "due_date": None,
        "due_date_time": False,
        "priority": None,
        "assignee": None,
        "status": "to do"
    }
    return api_post(f"/folder/{folder_id}/list", payload)

def get_list_custom_fields(list_id: str) -> List[Dict]:
    """Discover existing custom fields on a list."""
    try:
        data = api_get(f"/list/{list_id}/field")
        return data.get("fields", [])
    except Exception as e:
        print(f"Could not fetch fields for list {list_id}: {e}")
        return []

def print_field_setup_instructions(list_id: str):
    print("\n" + "="*60)
    print("RECOMMENDED CUSTOM FIELDS TO CREATE IN CLICKUP UI")
    print(f"For List ID: {list_id}")
    print("="*60)
    fields = [
        ("YouTube URL", "URL"),
        ("Official Video ID", "Short Text"),
        ("Upload Date", "Date"),
        ("View Count", "Number"),
        ("Duration (min)", "Number"),
        ("Language", "Dropdown", "English,Hindi,Bilingual"),
        ("Source", "Dropdown", "Official,External Podcast"),
        ("Categories / Tags", "Labels"),  # or multi-select
        ("Playlist", "Labels"),
        ("Has Transcript/Summary", "Checkbox"),
        ("Curation Status", "Dropdown", "To Do,In Progress,Done,Needs Review,Verified"),
        ("Notes / Excerpt", "Long Text"),
    ]
    for i, f in enumerate(fields, 1):
        name, ftype = f[0], f[1]
        extras = f" (options: {f[2]})" if len(f) > 2 else ""
        print(f"  {i}. {name} — Type: {ftype}{extras}")
    print("\nAfter creating them in the UI (List settings → Custom Fields):")
    print("  Re-run this script or the sync script to discover their IDs.")
    print("  Then add the IDs to your .env as CLICKUP_FIELD_xxx=...")
    print("="*60 + "\n")

def discover_and_print_ids():
    print("=== ClickUp Discovery ===")
    if not HEADERS["Authorization"]:
        print("ERROR: CLICKUP_API_TOKEN not set in .env")
        return

    teams = get_teams()
    if not teams:
        print("No teams/workspaces found.")
        return

    print("\nWorkspaces (Teams):")
    for t in teams:
        print(f"  ID: {t['id']}  Name: {t['name']}")

    # Pick first for demo; in interactive you would choose
    team = teams[0]
    team_id = team["id"]
    print(f"\nUsing first workspace: {team['name']} ({team_id})")

    spaces = list_spaces(team_id)
    print("\nExisting Spaces:")
    for s in spaces:
        print(f"  ID: {s['id']}  Name: {s['name']}")

    # Try to find or suggest "Guru Pashupati Archive"
    target_space = None
    for s in spaces:
        if "pashupati" in s["name"].lower() or "guru" in s["name"].lower() or "archive" in s["name"].lower():
            target_space = s
            break

    if not target_space and spaces:
        target_space = spaces[0]

    if target_space:
        print(f"\nUsing space: {target_space['name']} ({target_space['id']})")
        folders = list_folders(target_space["id"])
        print("Folders in space:")
        for f in folders:
            print(f"  ID: {f['id']}  Name: {f['name']}")
        # Look for "YouTube Repository"
        target_folder = next((f for f in folders if "youtube" in f["name"].lower() or "repository" in f["name"].lower()), None)
        if target_folder:
            print(f"Using folder: {target_folder['name']}")
            lists = list_lists(target_folder["id"])
            for l in lists:
                print(f"  List ID: {l['id']}  Name: {l['name']}")
                fields = get_list_custom_fields(l["id"])
                if fields:
                    print(f"    Existing fields ({len(fields)}):")
                    for fld in fields[:10]:
                        print(f"      {fld.get('name')}: {fld.get('id')} (type: {fld.get('type')})")
                print_field_setup_instructions(l["id"])
    else:
        print("\nNo suitable space found. You can create one.")

    print("\nRecommended .env entries (fill these after creating):")
    print(f"CLICKUP_WORKSPACE_ID={team_id}")
    if target_space:
        print(f"CLICKUP_SPACE_ID={target_space['id']}")
    print("CLICKUP_LIST_ID=          # paste the 'All Videos' list ID here")

def main():
    print("Guru Pashupati ClickUp Setup Helper")
    print("====================================")

    if not os.getenv("CLICKUP_API_TOKEN"):
        print("Please set CLICKUP_API_TOKEN in .env first (see .env.example)")
        print("Get token from ClickUp → Settings → Apps → API Token (personal)")
        return

    discover_and_print_ids()

    print("\nNext steps:")
    print("1. Create the Space / Folder / List in UI if the script didn't.")
    print("2. Add the custom fields listed above to your 'All Videos' list.")
    print("3. Run: python scripts/sync_to_clickup.py --help")
    print("4. Populate .env with the IDs the script printed.")

if __name__ == "__main__":
    main()