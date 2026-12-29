import { parse } from 'smol-toml'
import { highlight } from './highlight.js'

// Each product's use cases are in its folder under .garden, proved by the Robot tests tagged with them.
const files = import.meta.glob(['../../.garden/garden.toml', '../../.garden/*/garden.toml'], { eager: true, query: '?raw', import: 'default' })
const robot = Object.values(import.meta.glob('../../.garden/**/*.robot', { eager: true, query: '?raw', import: 'default' })).join('\n').split(/\s+/)
const tested = new Set(robot.filter((w) => w.startsWith('case:')))
const builtOn = { garden: ['sync'], marrow: ['vessel'] }
const order = ['vessel', 'marrow', 'sync', 'garden']
const catalog = Object.values(files).map((text) => parse(text)).map(({ app, scenario }) => ({
  ...app, needs: builtOn[app.id], scenario: scenario.map((s) => ({ ...s, case: (s.case ?? []).map((c) => ({ ...c, run: tested.has(`case:${app.id}/${s.id}/${c.id}`) })) })),
})).sort((a, b) => order.indexOf(a.id) - order.indexOf(b.id))
const runs = Object.values(import.meta.glob('../../docs/records/*-cases.json', { eager: true, import: 'default' }))
const results = new Map(runs.flatMap((r) => r.scenarios.map((c) => [c.at, c.passed])))
const looks = { passes: ['✓', 'text-green-700 dark:text-green-400'], fails: ['✗', 'text-red-700 dark:text-red-400'], untested: ['○', 'text-neutral-500'], planned: ['–', 'text-neutral-500'] }

function state(app, scenario, c) {
  if (!c.run) return 'planned'
  const passed = results.get(`${app.id}/${scenario.id}/${c.id}`)
  return passed === undefined ? 'untested' : passed ? 'passes' : 'fails'
}

/// Every application's scenarios and use cases, from .garden, and how the newest recorded runs went.
export function Finished() {
  return catalog.map((app) => {
    const scenarios = app.scenario.map((s) => ({ ...s, cases: (s.case ?? []).map((c) => ({ ...c, state: state(app, s, c) })) }))
    const all = scenarios.flatMap((s) => s.cases)
    const needs = (app.needs ?? []).map((id) => catalog.find((a) => a.id === id).name)
    return (
      <details key={app.id} className="not-prose my-3 rounded-lg border border-neutral-300 px-4 py-3 text-sm dark:border-neutral-700">
        <summary className="cursor-pointer">
          <strong>{app.name}</strong>: {all.filter((c) => c.state === 'passes').length} of {all.length} use cases pass{needs.length > 0 && `, built on ${needs.join(' and ')}`}
        </summary>
        {scenarios.map((s) => (
          <section key={s.id} className="mt-4">
            <h4 className="font-semibold">{s.name}</h4>
            <ul className="mt-1">
              {s.cases.map((c) => (
                <li key={c.id} className="flex gap-2 py-0.5">
                  <span role="img" aria-label={c.state} className={`w-4 shrink-0 ${looks[c.state][1]}`}>{looks[c.state][0]}</span>
                  {c.name}
                </li>
              ))}
            </ul>
          </section>
        ))}
      </details>
    )
  })
}

export function Shot({ src, alt, children, narrow }) {
  return (
    <figure>
      <img src={`/shots/${src}`} alt={alt} loading="lazy" className={narrow ? 'mx-auto max-h-[36rem] w-auto' : 'w-full'} />
      <figcaption className="text-center">{children}</figcaption>
    </figure>
  )
}

/// Medians from one of Garden's records, straight from docs/records: ours first, then the rivals.
export function Bars({ record, benchmark, title }) {
  const b = record.benchmarks.find((x) => x.name === benchmark)
  if (!b) throw new Error(`${record.product} has no benchmark called ${benchmark}`)
  const rows = b.contenders.map((c) => ({ name: c.name, value: c.median }))
  const most = Math.max(...rows.map((r) => r.value))
  return (
    <figure className="not-prose my-6 text-sm">
      <figcaption className="mb-2 font-medium">{title ?? benchmark}, median, less is better</figcaption>
      <table className="w-full">
        <tbody>
          {rows.map((r, i) => (
            <tr key={r.name}>
              <th scope="row" className="w-32 py-1 pr-3 text-left font-normal">{r.name}</th>
              <td className="py-1">
                <div className={`h-3 rounded-sm ${i ? 'bg-neutral-400 dark:bg-neutral-500' : 'bg-red-700 dark:bg-red-500'}`} style={{ width: `${Math.max(0.5, (100 * r.value) / most)}%` }} />
              </td>
              <td className="w-28 py-1 pl-3 text-right tabular-nums">{r.value.toLocaleString('en', { maximumSignificantDigits: r.value < 100 ? 3 : 4 })} {b.unit}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  )
}

export function Note({ children }) {
  return <aside className="my-6 border-l-4 border-red-700 bg-neutral-100 px-4 py-1 text-[0.95em] dark:border-red-500 dark:bg-neutral-900">{children}</aside>
}

// Case stays: a package may have both `Outgoing` and `outgoing`.
const slug = (text) => text.replace(/[^A-Za-z0-9]+/g, '-')
/// `code` in a comment, as code.
const words = (text) => text.split(/(`[^`]+`)/).map((t, i) => (t.startsWith('`') && t.length > 2 ? <code key={i}>{t.slice(1, -1)}</code> : t))
const Code = ({ children }) => <div dangerouslySetInnerHTML={{ __html: highlight(children) }} />

/// A package's reference: what it is for, what it may touch, and everything public in it.
export function Reference({ of: p }) {
  const files = p.files.filter((f) => f.items.length > 0)
  return (
    <>
      <p>{words(p.about)}</p>
      <table>
        <tbody>
          <tr><th scope="row">Source</th><td><code>{p.dir}/</code></td></tr>
          <tr><th scope="row">Kind</th><td>{p.program ? 'Program' : 'Library'}</td></tr>
          <tr><th scope="row">May use</th><td>{p.caps.length ? p.caps.map((c) => <code key={c} className="mr-2">{c}</code>) : <>no files, network, clock or processes (<code>caps: []</code>)</>}</td></tr>
          {p.ffi.length > 0 && <tr><th scope="row">Calls directly</th><td>{p.ffi.map((c) => <code key={c} className="mr-2">{c}</code>)}</td></tr>}
          <tr><th scope="row">Built on</th><td>{p.deps.length ? p.deps.map((d) => <code key={d} className="mr-2">{d}</code>) : 'only the standard library'}</td></tr>
        </tbody>
      </table>
      {files.length === 0 && <p>It has no public items.</p>}
      {files.map((f) => {
        const constants = f.items.filter((i) => i.kind === 'const')
        const name = f.file.replace('.blood', '')
        return (
          <section key={f.file}>
            <h2 id={`file-${slug(name)}`}>{f.file}</h2>
            {f.about && <p>{words(f.about)}</p>}
            {constants.length > 0 && <Code>{constants.map((c) => c.code).join('\n')}</Code>}
            {f.items.filter((i) => i.kind !== 'const').map((i) => (
              <section key={i.name}>
                <h3 id={`${slug(name)}-${slug(i.name)}`} className="font-mono">{i.name}</h3>
                {i.about && <p>{words(i.about)}</p>}
                <Code>{i.code}</Code>
              </section>
            ))}
          </section>
        )
      })}
    </>
  )
}
