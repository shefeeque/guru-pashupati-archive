# Guru Pashupati Resources Archive

Categorized, searchable archive of every public video from the official Guru Pashupati
YouTube channel (@gurupashupati, ~313K subscribers) — 215 videos with upload dates, view
counts, durations, playlists and theme tags.

- **Site**: `site/` — Astro + Tailwind static site (grid/table views, filters, thumbnails)
- **Data**: `data/videos_enriched.json` — the single file the site reads
- **Scripts**: `scripts/` — ingest → fetch metadata → build dataset
- **Hosting**: GitHub Pages (static), build via GitHub Actions

Everything here is metadata + links. No videos, no transcripts.

## Quick start

```bash
cd site
npm install
npm run dev      # http://localhost:4321
npm run build    # syncs data, builds to site/dist
```

## Data pipeline

Three steps, all resumable and cached:

```bash
python3 scripts/ingest_youtube.py --playlists   # channel + playlist index -> data/channel_videos_raw.json
python3 scripts/fetch_metadata.py               # per-video metadata -> data/metadata_cache/<id>.json
python3 scripts/build_dataset.py                # -> data/videos_enriched.json + data/playlists.json
```

Then `cd site && npm run build` (its `build` script copies the data in first).

Caches mean a rebuild only fetches what is new. `metadata_cache/` is committed so the
dataset can be rebuilt offline; `playlist_cache/` stores playlist membership.

### Dataset fields (per video)

`id, title, url, thumbnail, duration_seconds, duration_string, upload_date, view_count,
like_count, description, tags, language, categories[], playlists[], availability, is_short`

## Categorization

Keyword scoring in `scripts/build_dataset.py`: title match = 3 points, tags = 2,
description = 1; up to 3 labels above 3 points. The channel's own name and boilerplate
links are stripped before scoring so they don't tag everything as lineage content.
Taxonomy rationale: `docs/taxonomy.md`. Around 20% of videos remain "General / Other" —
those need manual review, not more keywords.

## Deploy

GitHub Actions builds `site/` and publishes to GitHub Pages on every push to `main`
(`.github/workflows/deploy.yml`). Vercel also works: root directory `site`, framework
Astro, build `npm run build`, output `dist`.

### First-time publish

The repo is committed locally but has no remote yet. One-time setup:

```bash
gh auth login                      # or: export GH_TOKEN=<personal access token with repo+workflow>
gh repo create guru-pashupati-archive --public --source=. --remote=origin --push
# then: Settings -> Pages -> Source: GitHub Actions (or)
gh api -X POST repos/:owner/guru-pashupati-archive/pages -f build_type=workflow
```

The workflow sets `PAGES_BASE=/guru-pashupati-archive/` so asset URLs resolve under the
project subpath; the site itself uses relative data/asset URLs, so it also works at a
domain root (Vercel, custom domain) without changes.

## Legacy

- `scripts/enrich_data.py` — superseded by `build_dataset.py` (kept as a shim).
- `scripts/setup_clickup.py`, `scripts/sync_to_clickup.py`, `data/clickup_task_map.json`
  — optional ClickUp mirror of the archive; not part of the site path.

  **ClickUp mirror status:** all 215 videos exist as tasks (230 total, including 14 for
  videos since removed from the channel), matched by the `Official Video ID` field and
  stored in `clickup_task_map.json`. Custom-field values are only populated on ~68 of them:
  the workspace has hit ClickUp's "custom field usages" plan limit, after which the API
  accepts writes and returns 200 while discarding them (ECODE `FIELD_033`). The sync script
  now detects that by reading back the first task and aborts with an explanation instead of
  reporting a fake success. Re-run it (idempotent) after upgrading the plan or when the
  quota resets. Titles, descriptions, URLs and video IDs are written everywhere.

- `data/videos.tsv`, `data/videos.json`, `data/video_archive.md` — earlier exports,
  kept for reference. `videos.tsv` has an extra channel column that the old parser
  mis-read; do not reuse it.
- `site-prototype-backup/` — pre-Astro prototype.

See `PROJECT_BRIEF.md` for original scope.
