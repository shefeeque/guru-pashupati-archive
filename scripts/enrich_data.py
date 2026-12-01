#!/usr/bin/env python3
"""
DEPRECATED — use scripts/build_dataset.py instead.

This script parsed data/videos.tsv, which has an unlabelled channel column
(`id|title|channel|duration|date|views|url`). Splitting on "|" shifted every
field, which is why older records carried duration="Guru Pashupati" and
url="NA|https://...".

It is kept as a thin shim so existing muscle memory still works:
    python scripts/enrich_data.py
rebuilds the dataset from the caches (no network needed).
"""

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    print("scripts/enrich_data.py is deprecated -> running scripts/build_dataset.py")
    print("(dates/views come from data/metadata_cache; refresh with scripts/fetch_metadata.py)\n")
    return subprocess.call([sys.executable, str(PROJECT_ROOT / "scripts" / "build_dataset.py")])


if __name__ == "__main__":
    sys.exit(main())
