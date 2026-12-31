// The first time an abbreviation appears on a page it must be spelled out (WCAG 3.1.4).
// `npm run lint:content` checks the source files, but most of this site's text is built from
// the schemas, code lists and vocabulary, where one description lands on several pages and
// cannot know which is first. So the first bare use on each built page is spelled out here,
// from the shared list in _data/abbreviations.json. New entries go in govfresh-ui.

// Headings and code keep their exact text, and a button's label stays short.
const SKIP = new Set(['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'code', 'pre', 'script', 'style', 'svg', 'button', 'nav', 'abbr'])
const VOID = new Set(['input', 'br', 'img', 'hr', 'meta', 'link', 'path', 'source', 'wbr'])
// Known to nearly every reader; the same words scripts/check-content.mjs allows.
const FAMILIAR = new Set(['URL', 'HTML', 'CSS', 'PDF', 'API', 'HTTP', 'CSV', 'JSON', 'XML', 'US'])

const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
const escapeHtml = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')

export function spellOut(html, abbreviations) {
  const start = html.indexOf('<main')
  const end = html.lastIndexOf('</main>')
  if (start < 0 || end < 0) return html

  // Split into tags and text, and note which text is ordinary prose.
  const parts = html.slice(start, end).split(/(<!--[\s\S]*?-->|<[^>]+>)/)
  const open = []
  const prose = []
  parts.forEach((part, i) => {
    if (i % 2 === 0) {
      if (part.trim() && !open.some((t) => t.skip)) prose.push(i)
      return
    }
    const tag = part.match(/^<(\/?)([a-zA-Z][a-zA-Z0-9]*)/)
    if (!tag) return
    const name = tag[2].toLowerCase()
    if (VOID.has(name) || part.endsWith('/>')) return
    if (tag[1]) {
      const at = open.map((t) => t.name).lastIndexOf(name)
      if (at >= 0) open.length = at
    } else {
      open.push({ name, skip: SKIP.has(name) || /class="[^"]*\bbtn\b/.test(part) })
    }
  })

  const text = prose.map((i) => parts[i]).join(' ').replace(/\s+/g, ' ').toLowerCase()
  for (const [abbr, full] of Object.entries(abbreviations)) {
    if (FAMILIAR.has(abbr) || text.includes(escapeHtml(full).toLowerCase())) continue
    // A number that belongs to the name stays with it: "ISO 4217", "BCP 47".
    const re = new RegExp(`(\\()?(?<![\\w/.-])(${escapeRe(abbr)}(?: \\d[\\d-]*)?)(?![\\w-])(\\))?`)
    const i = prose.find((n) => re.test(parts[n]))
    if (i === undefined) continue
    parts[i] = parts[i].replace(re, (m, left = '', use, right = '') =>
      left && right ? `(${use}, ${escapeHtml(full)})` : `${left}${use} (${escapeHtml(full)})${right}`)
  }
  return html.slice(0, start) + parts.join('') + html.slice(end)
}
