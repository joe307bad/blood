// The reference pages: every package's public items, read from the Blood sources at build time.
import { readFileSync, readdirSync } from 'node:fs'
import { dirname, join, relative } from 'node:path'

const root = process.env.REPO ?? join(process.cwd(), '..')
const skip = new Set(['node_modules', 'target', '.git', 'site', 'docs'])

function find(dir, name) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    if (skip.has(e.name)) return []
    const path = join(dir, e.name)
    return e.isDirectory() ? find(path, name) : e.name === name ? [path] : []
  })
}

/// The end of the block that opens at or after `from`: just past its closing brace.
function blockEnd(text, from) {
  let depth = 0
  for (let i = text.indexOf('{', from); i < text.length; i++) {
    if (text[i] === '{') depth++
    if (text[i] === '}' && --depth === 0) return i + 1
  }
  return text.length
}

/// A function's or layer's declaration without its body. `needs {…}` and `fails {…}` belong to it.
function header(text, from) {
  for (let i = from; i < text.length; i++) {
    if (text[i] !== '{') continue
    if (!/\b(needs|fails)\s*$/.test(text.slice(from, i))) return text.slice(from, i).trim()
    i = blockEnd(text, i) - 1
    const after = text.slice(i + 1).match(/^\s*(\{|needs|fails|requires|ensures)/)
    if (!after) return text.slice(from, i + 1).trim()
  }
  return text.slice(from).trim()
}

function items(text) {
  const out = []
  let docs = []
  let at = 0
  for (const line of text.split('\n')) {
    const from = at
    at += line.length + 1
    if (line.startsWith('///')) { docs.push(line.slice(3).trim()); continue }
    const m = line.match(/^(?:@.*\s)?(pub (?:[a-z]+ )*?(fn|const|struct|enum|service|layer|bundle|type|trait) ([\w.]+).*)/)
    if (m) {
      const start = from + line.indexOf(m[1])
      const kind = m[2]
      const code = kind === 'fn' || kind === 'layer' ? header(text, start)
        : kind === 'const' || kind === 'type' ? m[1]
        : text.slice(start, blockEnd(text, start))
      out.push({ kind, name: m[3], code, about: docs.join(' ') })
    }
    if (!line.startsWith('@') || m) docs = []
  }
  return out
}

/// The comment a file starts with, before its namespace.
const opening = (text) => (text.split(/^(?:namespace|Package)/m)[0].match(/^\/\/\/ ?(.*)$/gm) ?? []).map((l) => l.slice(3).trim()).join(' ')

export const packages = find(root, 'package.blood').map((path) => {
  const dir = dirname(path)
  const text = readFileSync(path, 'utf8')
  const name = text.match(/name:\s*"([^"]+)"/)[1]
  const files = readdirSync(dir).filter((f) => f.endsWith('.blood') && f !== 'package.blood' && !f.endsWith('tests.blood')).map((f) => {
    const source = readFileSync(join(dir, f), 'utf8')
    return { file: f, about: opening(source), items: items(source) }
  })
  return {
    name, folder: relative(root, dir).split('/')[0], dir: relative(root, dir), about: opening(text),
    program: /entry:/.test(text), caps: text.match(/^\s*(?:Package \{.*)?\bcaps:\s*\[([^\]]*)\]/m)?.[1].split(',').map((c) => c.trim()).filter(Boolean) ?? [],
    ffi: [...(text.match(/ffi:\s*Ffi \{[^}]*\}/s)?.[0].matchAll(/"([^"]+)"/g) ?? [])].map((m) => m[1]),
    deps: [...text.matchAll(/Dep \{ name: "([^"]+)"/g)].map((m) => m[1]), files,
  }
}).sort((a, b) => a.name.localeCompare(b.name))

/// The workspace's own folders. Each must have documentation; the build checks.
export const folders = readdirSync(root, { withFileTypes: true }).filter((e) => e.isDirectory() && !e.name.startsWith('.') && !['target', 'node_modules'].includes(e.name)).map((e) => e.name)
