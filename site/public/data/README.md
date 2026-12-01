Place a copy of `videos_enriched.json` here so the site can load it.

Run this from the project root after changes:

```bash
mkdir -p site/public/data
cp data/videos_enriched.json site/public/data/
```

For production builds on Vercel, you can add this copy step in a build script or use Astro's build hooks later.
