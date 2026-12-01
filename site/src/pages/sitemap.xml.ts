import type { APIRoute } from 'astro';
import { getVideos, categories, slugify } from '../lib/content';

const SITE = 'https://guru-pashupati-archive.pages.dev';

export const GET: APIRoute = () => {
  const urls = getVideos()
    .map(
      (v) => `  <url>
    <loc>${SITE}/v/${v.id}/</loc>
    <lastmod>${v.upload_date || '2026-01-01'}</lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.6</priority>
  </url>`,
    )
    .join('\n');

  const catUrls = categories()
    .map(
      (c) => `  <url>
    <loc>${SITE}/c/${slugify(c)}/</loc>
    <changefreq>monthly</changefreq>
    <priority>0.7</priority>
  </url>`,
    )
    .join('\n');

  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>${SITE}/</loc>
    <changefreq>weekly</changefreq>
    <priority>1.0</priority>
  </url>
  <url>
    <loc>${SITE}/playlists/</loc>
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>
${catUrls}
${urls}
</urlset>
`;

  return new Response(xml, {
    headers: { 'Content-Type': 'application/xml; charset=utf-8' },
  });
};
