import { renderToStaticMarkup } from 'react-dom/server'
import { folders, packages } from './api.js'
import { groups } from './nav.js'
import { Bars, Finished, Note, Reference, Shot } from './parts.jsx'

// With ONLY=plasma the site is that product's docs alone, at the root, for a domain of its own. Links
// to anything else lead to its source on GitHub.
const only = process.env.ONLY
const source = 'https://github.com/joe307bad/blood'
const brand = only ? groups.flatMap((g) => g.sections).find(([folder]) => folder === only)[1] : 'blood'
const shown = only ? groups.map((g) => ({ ...g, sections: g.sections.filter(([folder]) => folder === only) })).filter((g) => g.sections.length) : groups
function moved(path) {
  if (!only || !path.startsWith('/') || path.startsWith('/shots/')) return path
  const [, folder, rest = ''] = path.match(/^\/docs\/([^/#]+)\/?(.*)$/) ?? []
  if (folder === only) return `/${rest}`
  if (!folder) return source
  const [page, id] = rest.split('#')
  if (page.startsWith('reference/')) return `${source}/tree/main/${folder}`
  return `${source}/blob/main/site/docs/${folder}/${page.replace(/\/$/, '') || 'index'}.mdx${id ? `#${id}` : ''}`
}
const components = { Bars, Finished, Note, Shot }
const guides = Object.entries(import.meta.glob('../docs/**/*.mdx', { eager: true })).map(([file, m]) => {
  const [, folder, name] = file.match(/docs\/([^/]+)\/([^/]+)\.mdx$/)
  return { ...m.frontmatter, Body: m.default, folder, path: moved(`/docs/${folder}/${name === 'index' ? '' : `${name}/`}`), order: name === 'index' ? 0 : m.frontmatter.order }
})
const posts = Object.entries(import.meta.glob('../content/blog/*.mdx', { eager: true }))
  .map(([file, m]) => ({ ...m.frontmatter, Body: m.default, path: `/blog/${file.match(/([^/]+)\.mdx$/)[1]}/` }))
  .sort((a, b) => b.date.localeCompare(a.date))

const sections = shown.flatMap((g) => g.sections.map(([folder, title]) => ({
  group: g.title, folder, title,
  guides: guides.filter((p) => p.folder === folder).sort((a, b) => a.order - b.order),
  reference: packages.filter((p) => p.folder === folder).map((p) => ({
    title: p.name, folder, reference: true, path: moved(`/docs/${folder}/reference/${p.name.replaceAll('.', '-')}/`),
    description: p.about || `The ${p.name} package.`, Body: () => <Reference of={p} />,
  })),
})))
if (!only) for (const f of folders) if (!sections.some((s) => s.folder === f && s.guides.length)) throw new Error(`${f}/ has no documentation: write site/docs/${f}/index.mdx`)
if (!only) for (const g of guides) if (!sections.some((s) => s.folder === g.folder)) throw new Error(`docs/${g.folder} isn't in src/nav.js`)
const docs = sections.flatMap((s) => [...s.guides, ...s.reference].map((p) => ({ ...p, kind: 'docs', section: s })))

const all = docs.map((p) => ({ ...p, label: only ? 'Docs' : `Docs / ${p.section.title}` }))
export const pages = only ? all : [
  { path: '/', kind: 'home', title: 'Blood, from the button to the boot', description: 'Native Mac and iPhone apps, a sync engine, a container runtime and an operating system, written in one language and measured against what they would replace.' },
  ...all,
  { path: '/blog/', kind: 'blog', title: 'Blog', description: 'What we built, how fast it is, and what is still missing.', label: 'Blog' },
  ...posts.map((p) => ({ ...p, kind: 'post', label: 'Blog' })),
]

const day = (date) => new Date(`${date}T00:00:00Z`).toLocaleDateString('en-GB', { dateStyle: 'long', timeZone: 'UTC' })
const prose = 'prose prose-neutral dark:prose-invert max-w-none prose-headings:tracking-tight prose-headings:scroll-mt-20 prose-a:decoration-neutral-400 prose-a:underline-offset-4 prose-img:rounded-lg prose-code:font-medium prose-code:before:content-none prose-code:after:content-none prose-th:text-left'
const focus = 'rounded focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-red-700 dark:focus-visible:outline-red-400'

function Header({ kind }) {
  const link = (href, text, on) => <a href={href} aria-current={on ? 'true' : undefined} className={`py-2 ${focus} ${on ? 'font-semibold' : 'text-neutral-600 hover:text-neutral-950 dark:text-neutral-400 dark:hover:text-white'}`}>{text}</a>
  return (
    <header className="sticky top-0 z-20 border-b border-neutral-200 bg-white dark:border-neutral-800 dark:bg-neutral-950">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-2 focus:bg-white focus:px-3 focus:py-1 dark:focus:bg-neutral-950">Skip to content</a>
      <nav aria-label="Site" className="mx-auto flex h-14 max-w-7xl items-center gap-6 px-5 text-sm">
        <a href="/" className={`mr-auto flex items-center gap-2 text-base font-bold tracking-tight ${focus}`}><span aria-hidden className="size-3 rounded-full rounded-tl-none bg-red-700 rotate-45 dark:bg-red-500" />{brand}</a>
        {only ? link(source, 'GitHub') : <>{link('/docs/start/', 'Docs', kind === 'docs')}{link('/blog/', 'Blog', kind === 'blog' || kind === 'post')}</>}
      </nav>
    </header>
  )
}

/// Folder, then its pages, then the open page's own headings.
function Tree({ page, headings }) {
  const item = (p) => {
    const here = p.path === page.path
    return (
      <li key={p.path}>
        <a href={p.path} aria-current={here ? 'page' : undefined} className={`block py-1 pl-3 ${focus} ${here ? 'font-semibold text-red-800 dark:text-red-400' : 'text-neutral-600 hover:text-neutral-950 dark:text-neutral-400 dark:hover:text-white'} ${p.reference ? 'font-mono text-[0.8rem]' : ''}`}>{p.order === 0 ? 'Overview' : p.title}</a>
        {here && headings.length > 1 && (
          <ul className="mb-2 ml-3 border-l border-neutral-200 dark:border-neutral-800">
            {headings.map((h) => (
              <li key={h.id}>
                <a href={`#${h.id}`} className={`block py-0.5 text-[0.8rem] text-neutral-600 hover:text-neutral-950 dark:text-neutral-400 dark:hover:text-white ${focus} ${h.level === 3 ? 'pl-6' : 'pl-3'}`} dangerouslySetInnerHTML={{ __html: h.html }} />
              </li>
            ))}
          </ul>
        )}
      </li>
    )
  }
  return shown.map((g) => (
    <div key={g.title} className="mb-6">
      {!only && <h2 className="mb-1 text-xs font-semibold text-neutral-500 dark:text-neutral-400">{g.title}</h2>}
      {sections.filter((s) => s.group === g.title).map((s) => (
        <details key={s.folder} open={s.folder === page.folder} className="group/section">
          <summary className={`flex cursor-pointer list-none items-center justify-between py-1.5 text-sm font-medium ${focus}`}>{s.title}<Arrow /></summary>
          <ul className="mb-3 text-sm">
            {s.guides.map(item)}
            {s.reference.length > 0 && (
              <li>
                <details open={!!page.reference && s.folder === page.folder} className="group/section">
                  <summary className={`flex cursor-pointer list-none items-center justify-between py-1 pl-3 text-neutral-600 dark:text-neutral-400 ${focus}`}>Reference<Arrow /></summary>
                  <ul className="pl-3">{s.reference.map(item)}</ul>
                </details>
              </li>
            )}
          </ul>
        </details>
      ))}
    </div>
  ))
}
const Arrow = () => <svg aria-hidden viewBox="0 0 12 12" className="mr-1 size-3 text-neutral-400 [[open]>summary>&]:rotate-90"><path d="M4 2l4 4-4 4" fill="none" stroke="currentColor" strokeWidth="1.5" /></svg>

function Docs({ page, body, headings }) {
  const i = docs.findIndex((p) => p.path === page.path)
  const [before, after] = [docs[i - 1], docs[i + 1]]
  const name = (p) => (p.order === 0 ? p.section.title : p.title)
  const step = (p, word) => p && <a href={p.path} className={`block ${focus} ${word === 'Next' ? 'ml-auto text-right' : ''}`}><span className="block text-xs text-neutral-500 dark:text-neutral-400">{word}</span><span className="font-medium text-red-800 dark:text-red-400">{name(p)}</span></a>
  return (
    <div className="mx-auto max-w-7xl px-5 lg:grid lg:grid-cols-[16rem_minmax(0,1fr)] lg:gap-12">
      <nav aria-label="Documentation" className="lg:sticky lg:top-14 lg:h-[calc(100dvh-3.5rem)] lg:overflow-y-auto lg:border-r lg:border-neutral-200 lg:py-8 lg:pr-4 lg:dark:border-neutral-800">
        <details className="menu border-b border-neutral-200 py-3 lg:hidden dark:border-neutral-800"><summary className={`cursor-pointer font-medium ${focus}`}>All documentation</summary><div className="pt-4"><Tree page={page} headings={headings} /></div></details>
        <div className="hidden lg:block"><Tree page={page} headings={headings} /></div>
      </nav>
      <main id="main" className="max-w-3xl py-8 lg:py-10">
        {(!only || page.reference) && <p className="text-sm text-neutral-500 dark:text-neutral-400">{page.section.title}{page.reference && ' / Reference'}</p>}
        <h1 className={`mt-1 text-3xl font-bold tracking-tight ${page.reference ? 'font-mono' : ''}`}>{page.title}</h1>
        {!page.reference && <p className="mt-3 text-lg text-neutral-600 dark:text-neutral-400">{page.description}</p>}
        <div className={`mt-8 ${prose}`} dangerouslySetInnerHTML={{ __html: body }} />
        <nav aria-label="Next and previous" className="mt-16 flex border-t border-neutral-200 pt-6 text-sm dark:border-neutral-800">{step(before, 'Previous')}{step(after, 'Next')}</nav>
      </main>
    </div>
  )
}

const Home = ({ page }) => (
  <main id="main" className="mx-auto max-w-3xl px-5 py-16">
    <h1 className="text-4xl font-bold tracking-tight text-balance">{page.title}</h1>
    <p className="mt-4 text-lg text-neutral-600 dark:text-neutral-400">{page.description}</p>
    <p className="mt-6 flex gap-6 font-medium"><a className={`text-red-800 underline underline-offset-4 dark:text-red-400 ${focus}`} href="/docs/start/">Read the docs</a><a className={`text-red-800 underline underline-offset-4 dark:text-red-400 ${focus}`} href={posts[0].path}>Read the story</a></p>
    <dl className="mt-12 divide-y divide-neutral-200 border-y border-neutral-200 dark:divide-neutral-800 dark:border-neutral-800">
      {sections.filter((s) => s.group === 'Products').map((s) => (
        <div key={s.folder} className="py-4 sm:grid sm:grid-cols-[8rem_1fr]"><dt><a className={`font-semibold underline decoration-neutral-400 underline-offset-4 ${focus}`} href={`/docs/${s.folder}/`}>{s.title}</a></dt><dd className="text-neutral-600 dark:text-neutral-400">{s.guides[0].description}</dd></div>
      ))}
    </dl>
  </main>
)
const Blog = ({ page }) => (
  <main id="main" className="mx-auto max-w-2xl px-5 py-16">
    <h1 className="text-3xl font-bold tracking-tight">{page.title}</h1>
    {posts.map((p) => (
      <article key={p.path} className="mt-10">
        <time dateTime={p.date} className="text-sm text-neutral-500 dark:text-neutral-400">{day(p.date)}</time>
        <h2 className="mt-1 text-xl font-semibold"><a className={`underline decoration-neutral-400 underline-offset-4 ${focus}`} href={p.path}>{p.title}</a></h2>
        <p className="mt-2 text-neutral-600 dark:text-neutral-400">{p.description}</p>
      </article>
    ))}
  </main>
)
const Post = ({ page, body }) => (
  <main id="main" className="mx-auto max-w-2xl px-5 py-16">
    <article>
      <time dateTime={page.date} className="text-sm text-neutral-500 dark:text-neutral-400">{day(page.date)}</time>
      <h1 className="mt-2 text-4xl font-bold tracking-tight text-balance">{page.title}</h1>
      <div className={`mt-8 ${prose}`} dangerouslySetInnerHTML={{ __html: body }} />
    </article>
  </main>
)

const Lost = ({ page }) => (
  <main id="main" className="mx-auto max-w-2xl px-5 py-16">
    <h1 className="text-3xl font-bold tracking-tight">{page.title}</h1>
    <p className="mt-4"><a className={`underline underline-offset-4 ${focus}`} href="/">Go to the first page</a></p>
  </main>
)

/// A whole page. `assets` is what goes in the head; `url` turns a path into an absolute address.
export function render(page, { assets, url }) {
  const body = page.Body ? renderToStaticMarkup(<page.Body components={components} />).replace(/ href="(\/[^"]*)"/g, (_, to) => ` href="${moved(to)}"`) : ''
  const headings = [...body.matchAll(/<h([23]) id="([^"]+)"[^>]*>(.*?)<\/h\1>/gs)]
    .map(([, level, id, html]) => ({ level: Number(level), id, html: html.replace(/<(?!\/?code)[^>]+>/g, '') }))
    .filter((h) => !page.reference || h.level === 2)
  const View = { lost: Lost, home: Home, docs: Docs, blog: Blog, post: Post }[page.kind]
  const title = page.kind === 'home' ? page.title : `${page.order === 0 || page.reference ? `${page.title} documentation` : page.title}${only && page.order === 0 ? '' : ` | ${brand}`}`
  const image = url(card(page))
  const html = renderToStaticMarkup(
    <html lang="en">
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <meta name="color-scheme" content="light dark" />
        <title>{title}</title>
        <meta name="description" content={page.description} />
        <link rel="canonical" href={url(page.path)} />
        <link rel="icon" href="/shots/icon.png" />
        <meta property="og:site_name" content={brand} />
        <meta property="og:type" content={page.kind === 'post' ? 'article' : 'website'} />
        <meta property="og:title" content={page.title} />
        <meta property="og:description" content={page.description} />
        <meta property="og:url" content={url(page.path)} />
        <meta property="og:image" content={image} />
        <meta property="og:image:type" content="image/png" />
        <meta property="og:image:width" content="1200" />
        <meta property="og:image:height" content="630" />
        <meta property="og:image:alt" content={`${page.title}. ${page.description}`} />
        {page.date && <meta property="article:published_time" content={page.date} />}
        <meta name="twitter:card" content="summary_large_image" />
        <meta name="assets" />
      </head>
      <body className="bg-white text-neutral-900 antialiased dark:bg-neutral-950 dark:text-neutral-100">
        <Header kind={page.kind} />
        <View page={page} body={body} headings={headings} />
      </body>
    </html>,
  )
  return `<!doctype html>${html.replace('<meta name="assets"/>', () => assets)}`
}
export const card = (page) => `/og${page.path === '/' ? '/index' : page.path.replace(/\/$/, '')}.png`
