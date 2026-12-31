// The external standards schemaGov profiles against — kept outside
// _data/ deliberately: Eleventy treats every _data/*.js file's default
// export as global template data, and a file with more than one export
// (the STANDARDS array, the linkifyTerms function) gets exposed as its
// raw module-namespace object instead, not the array itself, breaking
// anything that tries to iterate or paginate over it. _data/standards.js
// imports STANDARDS from here and re-exports a clean, single default.
export const STANDARDS = [
  {
    slug: 'schema-org',
    name: 'schema.org',
    aliases: [],
    org: 'schema.org community (Google, Microsoft, Yahoo, Yandex)',
    url: 'https://schema.org',
    description: 'The general vocabulary schemaGov builds on. Every part of schemaGov maps back to it.',
  },
  {
    slug: 'wikidata',
    name: 'Wikidata QID',
    aliases: [],
    org: 'Wikimedia Foundation',
    url: 'https://www.wikidata.org/wiki/Wikidata:Identifiers',
    description: 'A free knowledge base. Its fixed IDs (QIDs) let schemaGov records link up with any other data that also uses Wikidata.',
  },
  {
    slug: 'akoma-ntoso',
    name: 'Akoma Ntoso',
    aliases: [],
    org: 'OASIS LegalDocML Technical Committee',
    url: 'https://www.oasis-open.org/committees/tc_home.php?wg_abbrev=legaldocml',
    description: 'An XML standard for marking the parts of laws and court papers, such as clauses and amendments, so computers can read them.',
  },
  {
    slug: 'w3c-org',
    name: 'W3C ORG',
    aliases: [],
    org: 'W3C',
    url: 'https://www.w3.org/TR/vocab-org/',
    description: 'A vocabulary for how groups are set up, how they change over time, and the roles people hold in them.',
  },
  {
    slug: 'popolo',
    name: 'Popolo',
    aliases: [],
    org: 'Popolo Project',
    url: 'https://www.popoloproject.com',
    description: 'An open spec for people, groups, and the roles that link them, in data about governments and lawmakers.',
  },
  {
    slug: 'eli',
    name: 'ELI',
    aliases: [],
    org: 'Publications Office of the European Union',
    url: 'https://eur-lex.europa.eu/eli-register/about.html',
    description: 'The European Legislation Identifier. It is a shared way to name and cite national and EU laws the same way in every country.',
  },
  {
    slug: 'open-civic-data',
    name: 'Open Civic Data',
    aliases: ['OCD'],
    org: 'Open Civic Data community',
    url: 'https://opencivicdata.org/',
    description: 'Shared rules, such as the OCD Division IDs, for naming voting areas and public bodies in a way that works in any country.',
  },
  {
    slug: 'open311-georeport-v2',
    name: 'Open311 GeoReport v2',
    aliases: [],
    org: 'Open311 community',
    url: 'https://wiki.open311.org/GeoReport_v2/',
    description: 'A standard API for sending and tracking non-emergency requests to a city, like reporting a pothole.',
  },
  {
    slug: 'fiscal-data-package',
    name: 'Fiscal Data Package',
    aliases: [],
    org: 'Frictionless Data (Open Knowledge Foundation)',
    url: 'https://specs.frictionlessdata.io/fiscal-data-package/',
    description: 'A spec for publishing budget and spending data that computers can read. It adds enough detail to compare numbers from different places.',
  },
  {
    slug: 'cofog',
    name: 'COFOG',
    aliases: [],
    org: 'United Nations Statistics Division',
    url: 'https://unstats.un.org/unsd/classifications/Family/Detail/4',
    description: 'The Classification of the Functions of Government. It sorts spending by purpose, such as health, schools or defence, so countries can be compared.',
  },
  {
    slug: 'gfsm-2014',
    name: 'GFSM 2014',
    aliases: [],
    org: 'International Monetary Fund',
    url: 'https://www.imf.org/external/Pubs/FT/GFS/Manual/2014/gfsfinal.pdf',
    description: "The IMF's Government Finance Statistics Manual. It sorts government spending by type, such as pay, goods or interest, not by purpose.",
  },
  {
    slug: 'ocds',
    name: 'Open Contracting Data Standard',
    aliases: ['OCDS'],
    org: 'Open Contracting Partnership',
    url: 'https://standard.open-contracting.org',
    description: 'A standard for publishing data on each step of a public contract, from planning to award to the work itself.',
  },
  {
    slug: 'sdmx',
    name: 'SDMX',
    aliases: ['Statistical Data and Metadata eXchange'],
    org: 'BIS, ECB, Eurostat, IMF, OECD, UN, World Bank',
    url: 'https://sdmx.org',
    description: 'The world standard for sharing statistics and what they mean. schemaGov maps to it but does not adopt it, because the schema.org Observation is a smaller model.',
  },
  {
    slug: 'dcat',
    name: 'DCAT / DCAT-AP',
    aliases: [],
    org: 'W3C; DCAT-AP profile maintained by the European Commission',
    url: 'https://www.w3.org/TR/vocab-dcat-3/',
    description: 'A vocabulary for describing datasets and data catalogs, so people can find and link them across data portals.',
  },
  {
    slug: 'cap',
    name: 'Common Alerting Protocol (OASIS)',
    aliases: ['CAP 1.2 (OASIS)'],
    org: 'OASIS Emergency Management Technical Committee',
    url: 'https://docs.oasis-open.org/emergency/cap/v1.2/CAP-v1.2-os.html',
    description: 'A standard for the shape of public warning messages, so every kind of alert system can share them the same way.',
  },
  {
    slug: 'blds',
    name: 'BLDS',
    aliases: [],
    org: 'PermitData.org',
    url: 'https://permitdata.org/',
    description: 'A shared data spec for building and land permits, so permit data from many local systems can be compared.',
  },
  {
    slug: 'nist-sp-1500-100',
    name: 'NIST SP 1500-100',
    aliases: [],
    org: 'National Institute of Standards and Technology',
    url: 'https://www.nist.gov/itl/voting/1500-100',
    description: 'A NIST report that sets a common data format for election results.',
  },
  {
    slug: 'open-referral-hsds',
    name: 'Open Referral / HSDS',
    aliases: [],
    org: 'Open Referral initiative',
    url: 'https://openreferral.org/',
    description: 'The Human Services Data Specification. It is an open standard for listing health and social services, so service directories can share them.',
  },
  {
    slug: 'cpsv-ap',
    name: 'CPSV-AP',
    aliases: ['Core Public Service Vocabulary Application Profile'],
    org: 'European Commission (SEMIC)',
    url: 'https://semiceu.github.io/CPSV-AP/releases/3.2.0/',
    description: 'The European Union\'s shared way to describe public services, including what they cost and who sets the price.',
  },
  {
    slug: 'oc4ids',
    name: 'Open Contracting for Infrastructure Data Standard',
    aliases: ['OC4IDS'],
    org: 'Open Contracting Partnership; CoST - the Infrastructure Transparency Initiative',
    url: 'https://standard.open-contracting.org/infrastructure/latest/en/',
    description: 'A standard for publishing data on building projects, such as roads and bridges, from the first plan to the finished work and its upkeep.',
  },
  {
    slug: 'gds-service-manual',
    name: 'GOV.UK Service Manual',
    aliases: ['GDS Service Manual'],
    org: 'Government Digital Service (UK)',
    url: 'https://www.gov.uk/service-manual',
    description: 'Advice on building online government services. It covers each stage: discovery, alpha, beta, live and retirement.',
  },
]

const escapeHtml = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')

// Flattened (name, alias) -> standard lookup, longest term first so e.g.
// "DCAT / DCAT-AP" matches before a bare "DCAT" mention would (there is no
// bare "DCAT" alias today, but the ordering rule stays in place for
// whichever standard is added next).
const TERMS = STANDARDS.flatMap((std) => [std.name, ...std.aliases].map((term) => [term, std.slug])).sort(
  (a, b) => b[0].length - a[0].length,
)

/**
 * Wraps the first mention of any standard's name or alias in plain text
 * with a link to that standard's own schemaGov page. Escapes the input
 * first — callers pass raw text, not markup, same contract as before.
 */
export function linkifyTerms(text) {
  if (!text) return ''
  let out = escapeHtml(text)
  for (const [term, slug] of TERMS) {
    // Lookarounds, not \b — \b is a word/non-word transition, which fails
    // to match at all when a term starts or ends on a non-word character
    // (e.g. "Common Alerting Protocol (OASIS)" — \b(OASIS)\b never
    // matches, since ")" is non-word and there's nothing word-ish right
    // after it). These check "not adjacent to a word character" directly,
    // which is what "don't match inside a larger word" actually means.
    const escaped = term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
    const re = new RegExp(`(?<![a-zA-Z0-9])${escaped}(?![a-zA-Z0-9])`)
    // Only match outside links already generated by an earlier (longer,
    // more specific) term — otherwise a shorter term that's a substring of
    // one already linked (e.g. "DCAT" inside a "DCAT / DCAT-AP" link's own
    // visible text) gets wrapped a second time, nesting <a> inside <a>.
    out = out
      .split(/(<a\b[^>]*>.*?<\/a>)/)
      .map((part) => (part.startsWith('<a') ? part : part.replace(re, `<a href="/standards/${slug}/">${term}</a>`)))
      .join('')
  }
  return out
}
