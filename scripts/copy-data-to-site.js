#!/usr/bin/env node
// Simple helper to keep the site data in sync.
// Paths are resolved relative to this script so it works from any cwd
// (npm run build runs it from site/).
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, '..');

const rootData = path.join(repoRoot, 'data/videos_enriched.json');
const siteDataDir = path.join(repoRoot, 'site/public/data');

if (!fs.existsSync(rootData)) {
  console.error('Root data file not found:', rootData);
  process.exit(1);
}

if (!fs.existsSync(siteDataDir)) {
  fs.mkdirSync(siteDataDir, { recursive: true });
}

fs.copyFileSync(rootData, path.join(siteDataDir, 'videos_enriched.json'));
console.log('✅ Data synced to site/public/data/videos_enriched.json');
