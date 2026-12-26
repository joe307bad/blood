import { readFileSync } from 'node:fs'
import { createHighlighter } from 'shiki'

// Blood's own TextMate grammar, from its repository (MIT, see grammar/LICENSE).
export const blood = { ...JSON.parse(readFileSync(new URL('../grammar/blood.tmLanguage.json', import.meta.url), 'utf8')), name: 'blood' }
export const themes = { light: 'github-light-default', dark: 'github-dark-default' }

const highlighter = await createHighlighter({ themes: Object.values(themes), langs: [blood] })
export const highlight = (code) => highlighter.codeToHtml(code, { lang: 'blood', themes, defaultColor: false })
