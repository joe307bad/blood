export function Shot({ src, alt, children, narrow }) {
  return (
    <figure>
      <img src={`./shots/${src}`} alt={alt} loading="lazy" className={narrow ? 'mx-auto max-h-[36rem] w-auto' : 'w-full'} />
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
