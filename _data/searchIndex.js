import fs from 'node:fs/promises'
import path from 'node:path'
import { STANDARDS } from '../_lib/standards.js'
import profilesData from './profiles.js'
import vocabularyData from './vocabulary.js'

const navData = JSON.parse(await fs.readFile(path.join(import.meta.dirname, 'nav.json'), 'utf8'))

/**
 * The site search index, in govfresh-ui's site-search shape (see
 * _includes/site-search.html): { kinds, entries: [{ k, n, h, a, w, d, t }] }.
 * A profile's field names and a term's codes and labels go in `a` (other
 * names), so `electoralSystem` (a field) or `fptp` (a code) still finds the
 * Elections profile and the ElectoralSystem code list. Longer text goes in
 * `t`: matched, never shown. Built from the same `_data` every page itself
 * is generated from, not scraped HTML, so the index can never say more
 * than the page actually does.
 */
export default async function () {
  const { built } = await profilesData()
  const kinds = [
    { id: 'profile', name: 'Profiles' },
    { id: 'term', name: 'Vocabulary' },
    { id: 'standard', name: 'Standards' },
    { id: 'page', name: 'Pages' }
  ]
  const entries = []
  const clean = (list) => [...new Set(list.filter(Boolean).map((x) => String(x).trim()).filter(Boolean))]
  const text = (list) => clean(list).join(' ')

  for (const b of built) {
    const names = []
    const more = []
    for (const s of b.schemas) {
      names.push(s.title)
      more.push(s.description)
      for (const f of s.fields) { names.push(f.name); more.push(f.description) }
    }
    entries.push({ k: 'profile', n: b.name, h: `/profiles/${b.slug}/`, a: clean(names), d: b.description, t: text(more) })
  }

  // Every vocabulary term (class, property, code list) has a page. A code list's own values
  // are other names too, so `fptp` still finds ElectoralSystem. Names that differ only by
  // letter case share one page and so one entry.
  const vocabulary = await vocabularyData()
  for (const g of vocabulary.groups) {
    const names = []
    const more = []
    let line = ''
    for (const m of g.members) {
      names.push(m.local, m.label)
      more.push(m.comment)
      if (m.codelist) {
        names.push(m.codelist.name)
        line = line || m.codelist.description
        more.push(m.codelist.description)
        for (const t of m.codelist.terms) { names.push(t.code, t.name); more.push(t.description) }
      }
      line = line || m.comment
    }
    const title = g.members.find((m) => m.codelist)?.codelist.name || g.title
    entries.push({ k: 'term', n: title, h: `/v1/${g.canonical}/`, a: clean(names).filter((x) => x !== title), d: line, t: text(more) })
  }

  for (const std of STANDARDS) {
    entries.push({ k: 'standard', n: std.name, h: `/standards/${std.slug}/`, d: std.description })
  }

  // The handful of static pages, matched by title.
  for (const item of navData.docs) {
    entries.push({ k: 'page', n: item.title, h: item.url })
  }
  entries.push({ k: 'page', n: 'Home', h: '/', d: 'schemaGov: a shared vocabulary for government operations' })
  entries.push({ k: 'page', n: 'Site index', h: '/site-index/', d: 'Every page on the site' })

  // Drop empty fields so the file stays small.
  for (const e of entries) for (const key of Object.keys(e)) {
    if (e[key] === undefined || e[key] === '' || (Array.isArray(e[key]) && !e[key].length)) delete e[key]
  }
  return { kinds, entries }
}
