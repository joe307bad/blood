import { createRoot } from 'react-dom/client'
import './style.css'
import { Bars, Shot } from './parts.jsx'
import Post, { date, title } from './posts/from-the-button-to-the-boot.mdx'

createRoot(document.getElementById('root')).render(
  <article className="prose prose-neutral dark:prose-invert mx-auto max-w-2xl px-5 py-16 prose-img:rounded-lg prose-code:before:content-none prose-code:after:content-none prose-headings:tracking-tight">
    <time className="text-sm text-neutral-500">{date}</time>
    <h1 className="mt-2">{title}</h1>
    <Post components={{ Bars, Shot }} />
  </article>,
)
