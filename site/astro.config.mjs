import { defineConfig } from 'astro/config';
import tailwind from '@astrojs/tailwind';
import { fileURLToPath } from 'url';

// https://astro.build/config
export default defineConfig({
  site: 'https://guru-pashupati-archive.pages.dev', // update after deploy
  integrations: [tailwind()],
  output: 'static',
  // Keep the build cache out of node_modules (which can end up root-owned after
  // a sudo npm install) so local builds never fail on permission errors.
  vite: {
    cacheDir: fileURLToPath(new URL('./.astro-cache', import.meta.url)),
  },
});
