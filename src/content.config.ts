import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';

// Each project is one Markdown file in src/content/projects/.
// Add a project = add a file. The list and detail pages update themselves.
const projects = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/projects' }),
  schema: z.object({
    title: z.string(),
    summary: z.string(),
    category: z.enum(['F1', 'Energy', 'Music', 'Other']),
    status: z.enum(['live', 'in-progress', 'planned']),
    stack: z.array(z.string()),
    order: z.number().default(100),
    repo: z.string().url().optional(),
    demo: z.string().optional(),
  }),
});

export const collections = { projects };
