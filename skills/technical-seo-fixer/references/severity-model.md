# Severity model: rank fixes by traffic at stake

The point is order. A broken page earning 900 clicks a month matters more than 400 missing alt tags.

## Base severity by issue (1 to 10)
| Base | Issues | Why |
|---|---|---|
| 10 | Server errors (5xx) | Google slows crawling and drops pages that keep failing |
| 9 | noindex on sitemap URLs; sitemap URLs blocked by robots.txt | You ask Google to index a page and forbid it at once |
| 8 | 404s with internal links; fetch errors; cross-domain canonical; canonical to a broken URL | Equity and crawl wasted; rankings handed away |
| 7 | Missing title; sitemap lists non-200 URLs; Google "crawled, not indexed" | Page cannot compete or is excluded |
| 6 | Sitemap URL canonicalised elsewhere; Google chose a different canonical | Duplicate signals split |
| 5 | Redirect chains; orphan pages; 404 with no links; poor Core Web Vitals (field) | Slower discovery, weaker pages |
| 4 | Duplicate titles; missing H1; slow server response | Weak relevance or speed |
| 3 | Thin content; deep pages; internal links to redirects; missing canonical; short titles; CWV needs improvement | Gradual drag |
| 1 to 2 | Long titles; missing or duplicate meta descriptions; multiple H1s; images without alt; http links | Cosmetic; batch them |

## Traffic factor
`1 + log10(1 + clicks + impressions / 20)` over 28 days. A page with no traffic scores 1x. 100 clicks scores about 3x. 10,000 clicks scores about 5x. Logarithmic on purpose: one huge page should not bury twenty mid pages.

## Priority
| Priority | Rule | Timing |
|---|---|---|
| P0 | Ticket score 40+, or any page with clicks that is broken, noindexed, blocked or not indexed | This week |
| P1 | Score 15+ | This sprint |
| P2 | Score 5+, or any cosmetic issue (base under 4) regardless of score | Backlog, batch |
| P3 | Below 5 | Note only |

## Core Web Vitals thresholds (p75 of real users)
| Metric | Good | Needs improvement | Poor |
|---|---|---|---|
| LCP | up to 2.5 s | 2.5 to 4 s | over 4 s |
| INP | up to 200 ms | 200 to 500 ms | over 500 ms |
| CLS | up to 0.1 | 0.1 to 0.25 | over 0.25 |
Core Web Vitals are a light ranking signal; treat them as P0 only when the template also converts poorly or field data is poor across the origin.

## Sources
- Google Search Central, Core Web Vitals and page experience: developers.google.com/search/docs/appearance/core-web-vitals
- web.dev, Defining the Core Web Vitals thresholds: web.dev/articles/defining-core-web-vitals-thresholds
- Google Search Central, Canonicalization and consolidating duplicate URLs: developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls
- Google Search Console Help, Page indexing report states: support.google.com/webmasters/answer/7440203
