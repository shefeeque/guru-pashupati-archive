# Guru Pashupati Resources — Astro Site

Static Astro + Tailwind site for the archive: thumbnail grid, table view, search,
category / playlist / language filters, sort by newest or most viewed.

## Local development

```bash
cd site
npm install
npm run sync-data   # copy data/videos_enriched.json into public/data
npm run dev         # http://localhost:4321
```

## Build

```bash
npm run build       # sync-data + astro build -> site/dist
npm run preview     # serve the built output
```

Notes on the build:
- `scripts/copy-data-to-site.js` resolves paths from its own location, so it works
  whether you run it from the repo root or from `site/`.
- `tailwind.config.mjs` must keep the `./src/**/*.{astro,...}` content glob — without it
  Tailwind purges every utility class and the page renders unstyled.
- Vite's cache is redirected to `site/.astro-cache` (see `astro.config.mjs`) because
  `node_modules` may be root-owned after a `sudo npm install`, which otherwise throws
  EACCES during builds.

## Deploy

**GitHub Pages (current):** `.github/workflows/deploy.yml` runs `npm ci && npm run build`
on every push to `main` and publishes `site/dist`. Enable it once under
Settings → Pages → Source: GitHub Actions.

**Vercel (alternative):** import the repo, Root Directory `site`, Framework Astro,
Build `npm run build`, Output `dist`.

## Data flow

```
scripts/ingest_youtube.py   -> data/channel_videos_raw.json
scripts/fetch_metadata.py   -> data/metadata_cache/<id>.json
scripts/build_dataset.py    -> data/videos_enriched.json
npm run sync-data           -> site/public/data/videos_enriched.json
astro build                 -> site/dist
```

The page fetches `/data/videos_enriched.json` at runtime and filters client-side, so
the deploy is fully static.

## Roadmap

- Build-time data import (smaller payload, real static HTML for SEO)
- Curated learning paths
- Per-video detail pages
- RSS / sitemap
