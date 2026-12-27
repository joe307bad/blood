// Builds the site into dist/, or serves it while you write: `npm run dev`.
// ONLY=plasma builds that product's docs alone into dist-plasma/, for a domain of its own.
// SITE_URL is where it will live, such as https://example.org/blood/. Pictures for shared links
// need it, because the sites that show them ask for a full address.
import { mkdir, readFile, rm, writeFile, readdir } from 'node:fs/promises'
import { existsSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { build, createServer } from 'vite'

process.chdir(import.meta.dirname)
const dist = process.env.ONLY ? `dist-${process.env.ONLY}` : 'dist'
const site = process.env.SITE_URL ? new URL(process.env.SITE_URL.replace(/\/?$/, '/')) : undefined
const base = (process.env.BASE = site?.pathname ?? '/')
const url = (path) => (site ? new URL(path.slice(1), site).href : base + path.slice(1))
/// Addresses in the pages start at the site's root; it may live in a folder.
const placed = (html) => (base === '/' ? html : html.replace(/ (href|src)="\/(?!\/)/g, ` $1="${base}`))
const dev = process.argv[2] === 'dev'
const vite = await createServer({ appType: 'custom', server: dev ? {} : { middlewareMode: true, hmr: false, watch: null } })

if (dev) {
  vite.middlewares.use(async (req, res, next) => {
    try {
      const path = new URL(req.url, 'http://x').pathname
      const { pages, render, card } = await vite.ssrLoadModule('/src/site.jsx')
      const page = pages.find((p) => p.path === path || p.path === `${path}/`)
      if (page) { res.setHeader('Content-Type', 'text/html'); return res.end(render(page, { url, assets: '<script type="module" src="/@vite/client"></script><script type="module" src="/src/client.js"></script>' })) }
      const drawn = pages.find((p) => card(p) === path)
      if (drawn) { const { draw } = await vite.ssrLoadModule('/src/og.js'); res.setHeader('Content-Type', 'image/png'); return res.end(await draw(drawn)) }
      next()
    } catch (e) { vite.ssrFixStacktrace(e); next(e) }
  })
  await vite.listen()
  vite.printUrls()
} else {
  // Emptied, not replaced: a server may be serving this very folder.
  await mkdir(dist, { recursive: true })
  for (const f of await readdir(dist)) await rm(join(dist, f), { recursive: true })
  await build({ logLevel: 'warn', build: { outDir: dist } })
  const entry = JSON.parse(await readFile(`${dist}/.vite/manifest.json`, 'utf8'))['src/client.js']
  await rm(`${dist}/.vite`, { recursive: true })
  const assets = `${entry.css.map((c) => `<link rel="stylesheet" href="/${c}">`).join('')}<script type="module" src="/${entry.file}"></script>`
  const { pages, render, card } = await vite.ssrLoadModule('/src/site.jsx')
  const { draw } = await vite.ssrLoadModule('/src/og.js')
  const made = new Map()
  for (const page of pages) {
    const html = render(page, { assets, url })
    made.set(page.path, html)
    for (const [file, data] of [[`${dist}${page.path}index.html`, placed(html)], [`${dist}${card(page)}`, await draw(page)]]) { await mkdir(dirname(file), { recursive: true }); await writeFile(file, data) }
  }
  if (process.env.ONLY) {
    const lost = { title: 'Page not found', description: 'It may have moved.', kind: 'lost', path: '/404' }
    await writeFile(join(dist, '404.html'), render(lost, { assets, url }))
    await writeFile(join(dist, 'robots.txt'), `User-agent: *\nAllow: /\n${site ? `Sitemap: ${url('/sitemap.txt')}\n` : ''}`)
    if (site) await writeFile(join(dist, 'sitemap.txt'), pages.map((p) => url(p.path)).join('\n') + '\n')
  }
  await vite.close()
  // Every link must lead somewhere, to the very heading it names.
  const broken = []
  for (const [path, html] of made) {
    const ids = [...html.matchAll(/ id="([^"]+)"/g)].map((m) => m[1])
    for (const id of ids) if (ids.indexOf(id) !== ids.lastIndexOf(id)) broken.push(`${path} has two elements called ${id}`)
    for (const [, to] of html.matchAll(/ (?:href|src)="([^"]+)"/g)) {
      if (/^[a-z]+:/.test(to)) continue
      const [target, id] = to.startsWith('#') ? [path, to.slice(1)] : to.split('#')
      const page = made.get(target)
      if (page ? id && !page.includes(` id="${id}"`) : !existsSync(join(dist, target)) || target.endsWith('/')) broken.push(`${path} links to ${to}`)
    }
  }
  if (broken.length) { console.error([...new Set(broken)].join('\n')); process.exit(1) }
  if (!site) console.warn('SITE_URL is not set: shared links will show no picture until it is.')
  console.log(`${made.size} pages, each with its picture, and no broken links`)
}
