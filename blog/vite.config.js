import mdx from '@mdx-js/rollup'
import tailwind from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import gfm from 'remark-gfm'
import { defineConfig } from 'vite'

// Relative paths, so the built page works from any folder.
export default defineConfig({
  base: './',
  plugins: [{ enforce: 'pre', ...mdx({ remarkPlugins: [gfm] }) }, react(), tailwind()],
})
