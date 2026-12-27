// The picture a link shows when it is shared: one per page, drawn while the site is built.
import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { Resvg } from '@resvg/resvg-js'
import satori from 'satori'

const need = createRequire(import.meta.url)
const font = (weight) => ({ name: 'Inter', weight, style: 'normal', data: readFileSync(need.resolve(`@fontsource/inter/files/inter-latin-${weight}-normal.woff`)) })
const fonts = [font(400), font(700)]
const box = (style, ...children) => ({ type: 'div', props: { style: { display: 'flex', ...style }, children } })
const shorten = (text, most) => (text.length <= most ? text : `${text.slice(0, text.lastIndexOf(' ', most)).replace(/[,.;:]$/, '')}…`)

const brand = process.env.ONLY ? process.env.ONLY[0].toUpperCase() + process.env.ONLY.slice(1) : 'blood'

export async function draw({ title, description, label }) {
  const size = title.length > 60 ? 60 : title.length > 28 ? 76 : 96
  const svg = await satori(
    box({ boxSizing: 'border-box', width: 1200, height: 630, flexDirection: 'column', justifyContent: 'space-between', padding: 72, background: '#171212', color: '#ffffff', fontFamily: 'Inter' },
      box({ alignItems: 'center', fontSize: 30, color: '#d6cccc' },
        box({ width: 26, height: 26, marginRight: 20, background: '#ef4444', borderRadius: '0 50% 50% 50%', transform: 'rotate(45deg)' }),
        box({ color: '#ffffff', fontWeight: 700 }, brand),
        box({ marginLeft: 24 }, label ?? '')),
      box({ flexDirection: 'column' },
        box({ fontSize: size, fontWeight: 700, lineHeight: 1.08, letterSpacing: '-0.03em' }, title),
        box({ marginTop: 28, fontSize: 34, lineHeight: 1.4, color: '#d6cccc' }, shorten(description, 150)))),
    { width: 1200, height: 630, fonts })
  return new Resvg(svg).render().asPng()
}
