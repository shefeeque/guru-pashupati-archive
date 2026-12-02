import type { APIRoute } from 'astro';
import { getVideos } from '../../lib/content';

/**
 * Authenticated catalogue for the interactive grid.
 *
 * The dataset is no longer shipped as a static file: middleware gates this route,
 * so the browser only gets it with a valid session.
 */
export const GET: APIRoute = async () => {
  const videos = getVideos();
  return new Response(JSON.stringify({ videos, total: videos.length }), {
    headers: {
      'content-type': 'application/json; charset=utf-8',
      'cache-control': 'private, max-age=60',
    },
  });
};
