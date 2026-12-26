import './style.css'

// The pages work without this. It adds a copy button to code, and closes the menu on a small
// screen once a heading on the same page has been chosen.
for (const pre of document.querySelectorAll('pre.shiki')) {
  const button = document.createElement('button')
  button.type = 'button'
  button.className = 'copy'
  button.textContent = 'Copy'
  button.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(pre.innerText.trimEnd()); button.textContent = 'Copied' } catch { button.textContent = 'Not allowed' }
    setTimeout(() => { button.textContent = 'Copy' }, 1500)
  })
  const box = document.createElement('div')
  box.className = 'code'
  pre.replaceWith(box)
  box.append(pre, button)
}
document.querySelector('details.menu')?.addEventListener('click', (e) => { if (e.target.closest('a[href^="#"]')) e.currentTarget.open = false })
