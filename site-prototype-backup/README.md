# Site – Guru Pashupati Resources Archive

Static website for browsing the categorized Guru Pashupati video library.

## Quick Start (Local)

```bash
cd site
# Simplest way
python3 -m http.server 8000
# or
npx serve .
```

Then open http://localhost:8000. The site loads `../data/videos_enriched.json`.

## How it works

- Pure static HTML + Tailwind (CDN) + vanilla JS.
- Client-side filtering and search.
- Data lives in the main `data/` folder (single source of truth).
- Very easy to host on GitHub Pages.

## Deployment to GitHub Pages (recommended)

1. Push this repo to GitHub.
2. Go to repo **Settings → Pages**.
3. Source: **Deploy from a branch** → `main` / `master` and folder `/site` (or root if you move files).
4. Save. Your site will be at `https://<your-username>.github.io/<repo-name>`.

For better GitHub Pages support, you can also move the site to the `docs/` folder later or configure a workflow.

## Ideas & Future Improvements

See main project README for full ideas.

## Data

The site is deliberately decoupled from the data. Run the existing scripts to refresh `data/videos_enriched.json` and the website automatically reflects the latest data.

## Philosophy

Keep it simple, fast, and GitHub-native. No heavy build step unless we decide to move to Astro.
