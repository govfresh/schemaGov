// The breadcrumb trail (govfresh-ui's breadcrumb.html): Home, Vocabulary,
// the term's set, then the term. A function, so each paginated page gets
// its own list; a list in front matter is shared by every page.
export default {
  eleventyComputed: {
    crumbs: (data) => [
      { label: 'Vocabulary', href: '/vocabulary/' },
      { label: data.term.setName, href: `/v1/${data.term.setSegment}/` },
    ],
  },
};
