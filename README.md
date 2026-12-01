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
python3 scripts/fetch_transcripts.py            # auto-captions -> data/transcripts/raw/<id>.<lang>.json3
python3 scripts/build_transcripts.py            # -> data/transcripts/<id>.json (timestamped segments)
python3 scripts/build_dataset.py                # -> data/videos_enriched.json + data/playlists.json
```

Caption coverage: **208 / 215 videos, 422,013 words** (18 Hindi talks transcribed from their
own `hi-orig` track, the rest from `en-orig`). Seven remain without a transcript: two have no
caption tracks at all, five serve HTTP 429 for every caption request because YouTube wants a
PO token for those tracks. `fetch_transcripts.py` is resumable and classifies each video
(`ok` / `none` / `failed` in `data/transcripts/status.json`), so re-running picks up anything
that was throttled. Note that requesting a *translated* track (e.g. `en` on a Hindi talk) is
what triggers 429 — always request the original track first.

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

## Artifacts and where they surface

| Artifact | Contents | Shown on the site as |
|---|---|---|
| `data/channel_videos_raw.json` | yt-dlp channel dump: id, title, duration, thumbnail | source of truth for the catalogue |
| `data/metadata_cache/<id>.json` | per-video date, views, likes, tags, full description | detail page "At a glance", tag chips, description block |
| `data/transcripts/raw/<id>.<lang>.json3` | raw YouTube captions (not committed, re-fetchable) | input for the transcript builder |
| `data/transcripts/<id>.json` | cleaned timestamped transcript (`t` seconds + text) | detail page transcript panel, in-page phrase search, timestamp deep links |
| `data/transcripts_index.json` | `[id, full text]` pairs | offline search tooling (not shipped — 2 MB+) |
| `data/playlists.json` + `playlist_cache/` | official playlists and membership | `/playlists/` page, playlist chips, playlist filter |
| `data/videos_enriched.json` | the merged dataset (215 records) | archive grid, category pages, detail pages, sitemap |
| `docs/taxonomy.md` | category keyword lists and rationale | category pages (`/c/<slug>/`) |
| `data/clickup_task_map.json` | video id → ClickUp task id | not displayed (internal curation mirror) |
| `site/dist/` | built site: 215 detail pages + 11 category pages + collections | deployed to Cloudflare Pages |

## Pages

| Route | Purpose |
|---|---|
| `/` | filterable archive grid (search, categories, playlists, language, transcript-only filter) |
| `/v/<videoId>/` | one page per talk: embed link, full metadata, description, tags, transcript with timestamps, related talks, JSON-LD |
| `/c/<category-slug>/` | server-rendered list for each theme, crawlable |
| `/playlists/` | official playlists with counts/views plus all theme buckets |
| `/sitemap.xml` | generated at build: home, collections, 11 categories, 215 talks |

Deep links on the grid: `/?cat=Karma%20%26%20Mahapaap&pl=Heal%20Your%20Karmas&q=mantra&lang=Hindi&sort=views`.

## Deploy

**Live: https://guru-pashupati-archive.pages.dev** (Cloudflare Pages, direct upload).

Two deploy paths, pick one:

**Cloudflare (current).** The Pages project `guru-pashupati-archive` was created from this
machine with `wrangler login` (OAuth, account `c8707b9c81b3c0c2f0ca331de76f8c6f`).
Manual redeploy after a data refresh:

```bash
cd site && npm run deploy      # builds, then uploads dist/ to Pages
```

Automatic deploys on push need two repo secrets (the workflow skips itself until both
exist, so pushes don't fail in the meantime):

```bash
gh secret set CLOUDFLARE_ACCOUNT_ID --body c8707b9c81b3c0c2f0ca331de76f8c6f
gh secret set CLOUDFLARE_API_TOKEN   # paste a token with "Cloudflare Pages: Edit"
```

Create the token at dash.cloudflare.com → My Profile → API Tokens → Create Token →
template "Edit Cloudflare Workers", then restrict it to Pages:Edit. **A Direct Upload
project cannot be converted to Git-connected** ("You cannot update the `source` object in
a Direct Uploads project"), so auto-deploy goes through Actions, not Pages' own Git
integration. To use Cloudflare's native Git builds instead, delete the project, create a
new one via Workers & Pages → Create → Pages → Connect to Git, and install the Cloudflare
GitHub App on the repo (root `site`, build `npm run build`, output `site/dist`).

**GitHub Pages (fallback).** `.github/workflows/deploy.yml` builds and publishes
`site/dist` to GitHub Pages on every push to `main`, with `PAGES_BASE=/guru-pashupati-archive/`
so asset URLs resolve under the project subpath. Delete that workflow if Cloudflare is the
only target. The site uses relative data/asset URLs, so it works at a domain root or a
subpath without code changes.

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
