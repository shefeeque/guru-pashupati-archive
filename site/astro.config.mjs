import { defineConfig } from 'astro/config';
import tailwind from '@astrojs/tailwind';
import cloudflare from '@astrojs/cloudflare';
import { fileURLToPath } from 'url';

// Authenticated research hub: every page is server-rendered so middleware can gate
// it. Tailwind stays for the existing markup.
export default defineConfig({
  site: 'https://guru-pashupati-archive.pages.dev',
  output: 'server',
  adapter: cloudflare({
    imageService: 'compile',
    platformProxy: { enabled: true },
  }),
  integrations: [tailwind()],
  vite: {
    // Keep the build cache out of node_modules (which can end up root-owned after
    // a sudo npm install) so local builds never fail on permission errors.
    cacheDir: fileURLToPath(new URL('./.astro-cache', import.meta.url)),
    // The dataset lives outside site/ (repo root data/); allow Vite to read it.
    server: { fs: { allow: ['..'] } },
  },
});
