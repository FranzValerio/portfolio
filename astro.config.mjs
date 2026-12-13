// @ts-check
import { createReadStream, existsSync } from 'node:fs';
import { join, normalize } from 'node:path';
import { defineConfig } from 'astro/config';

// With `npm run dev`, serve the local export in .f1-data/ at /f1-data (production reads it from S3).
const localF1Data = {
  name: 'local-f1-data',
  /** @param {import('vite').ViteDevServer} server */
  configureServer(server) {
    server.middlewares.use('/f1-data', (req, res) => {
      const path = normalize(decodeURIComponent((req.url ?? '/').split('?')[0]));
      const file = join(process.cwd(), '.f1-data', path);
      if (!path.endsWith('.json') || path.includes('..') || !existsSync(file)) {
        res.statusCode = 404;
        res.end();
        return;
      }
      res.setHeader('Content-Type', 'application/json');
      createReadStream(file).pipe(res);
    });
  },
};

// Static output: Amplify serves the files in dist/ straight from its CDN.
export default defineConfig({
  output: 'static',
  vite: { plugins: [localF1Data] },
  // Set this to your real domain once you connect one in Amplify
  // (used for canonical URLs and the sitemap later).
  // site: 'https://www.yourdomain.com',
});
