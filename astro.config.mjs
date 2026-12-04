// @ts-check
import { defineConfig } from 'astro/config';

// Static output: Amplify serves the files in dist/ straight from its CDN.
export default defineConfig({
  output: 'static',
  // Set this to your real domain once you connect one in Amplify
  // (used for canonical URLs and the sitemap later).
  // site: 'https://www.yourdomain.com',
});
