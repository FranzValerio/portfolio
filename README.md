# Portfolio

Personal portfolio built with [Astro](https://astro.build) and hosted on AWS Amplify.

## Run it locally

```bash
npm install
npm run dev        # http://localhost:4321
npm run build      # production build into dist/
```

## Make it yours

- `src/site.config.ts`: your name, tagline, links and skills.
- `src/pages/about.astro`: your bio.
- `src/content/projects/*.md`: one file per project. Add a file and it shows up on the site.
- `public/data/`: JSON files for the dashboards.

## Deploy to AWS Amplify

1. Push this folder to a GitHub repo.
2. In the AWS console, open **Amplify** → **Create new app** → **GitHub**, authorize, pick the repo and the `main` branch.
3. Amplify detects `amplify.yml` (build output: `dist`). Click **Save and deploy**.
4. Every push to `main` redeploys automatically.

## Project structure

```
amplify.yml               Amplify build settings
astro.config.mjs
src/
  site.config.ts          personal info (edit first)
  content.config.ts       project schema
  content/projects/       project write-ups (Markdown)
  components/ProjectCard.astro
  layouts/Base.astro      header, footer, meta tags
  pages/                  index, about, projects list + detail, 404
  styles/global.css
public/                   favicon, data files
```
