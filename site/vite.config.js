import mdx from '@mdx-js/rollup'
import rehypeShiki from '@shikijs/rehype'
import tailwind from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import rehypeSlug from 'rehype-slug'
import frontmatter from 'remark-frontmatter'
import gfm from 'remark-gfm'
import mdxFrontmatter from 'remark-mdx-frontmatter'
import { defineConfig } from 'vite'
import { blood, themes } from './src/highlight.js'

// Pictures and records come straight from docs/. BASE is set by build.mjs from SITE_URL.
export default defineConfig({
  base: process.env.BASE ?? '/',
  publicDir: '../docs',
  server: { fs: { allow: ['..'] } },
  plugins: [
    { enforce: 'pre', ...mdx({
      remarkPlugins: [gfm, frontmatter, mdxFrontmatter],
      rehypePlugins: [rehypeSlug, [rehypeShiki, { themes, defaultColor: false, langs: [blood, 'sh', 'toml', 'yaml', 'json', 'sql', 'dockerfile', 'jsx'] }]],
    }) },
    react(),
    tailwind(),
  ],
  build: { manifest: true, rollupOptions: { input: 'src/client.js' } },
})
