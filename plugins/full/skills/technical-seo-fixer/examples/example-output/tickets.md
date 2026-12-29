# Technical SEO fix tickets

15 tickets from 18 findings. Traffic data: yes.

## SEO-01 [P0] Internal links point to missing pages

- Affected URLs: 2. Clicks at stake (28 days): 35. Score: 24.1.
- Fix: 301 each URL to the closest live page, or update the links listed in links.csv. Remove from sitemap.
- Done when: re-crawl shows 0 URLs with `broken_4xx`.

| URL | Clicks | Detail |
|---|---|---|
| https://trailhen.example/discontinued | 35 | 0 internal links point here |
| https://trailhen.example/products/missing | 0 | 1 internal links point here |

## SEO-02 [P0] Sitemap lists non-200 URLs

- Affected URLs: 1. Clicks at stake (28 days): 35. Score: 22.5.
- Fix: Remove dead and redirected URLs from the sitemap generator.
- Done when: re-crawl shows 0 URLs with `sitemap_url_not_200`.

| URL | Clicks | Detail |
|---|---|---|
| https://trailhen.example/discontinued | 35 | 404 |

## SEO-03 [P0] Google has not indexed these URLs

- Affected URLs: 1. Clicks at stake (28 days): 12. Score: 19.3.
- Fix: Check coverage reason: improve content and internal links for 'crawled, not indexed'; fix fetch for errors.
- Done when: re-crawl shows 0 URLs with `not_indexed`.

| URL | Clicks | Detail |
|---|---|---|
| https://trailhen.example/orphan | 12 | Crawled - currently not indexed |

## SEO-04 [P1] Orphan pages (in sitemap, no internal links)

- Affected URLs: 2. Clicks at stake (28 days): 47. Score: 29.9.
- Fix: Link from relevant category, hub or related-content blocks.
- Done when: re-crawl shows 0 URLs with `orphan_in_sitemap`.

| URL | Clicks | Detail |
|---|---|---|
| https://trailhen.example/discontinued | 35 | no internal links found |
| https://trailhen.example/orphan | 12 | no internal links found |

## SEO-05 [P1] Pages in the sitemap are set to noindex

- Affected URLs: 1. Clicks at stake (28 days): 0. Score: 29.8.
- Fix: Decide per URL: remove noindex if the page should rank, or remove it from the sitemap.
- Done when: re-crawl shows 0 URLs with `noindex_in_sitemap`.

| URL | Clicks | Detail |
|---|---|---|
| https://trailhen.example/blog/flat-feet | 0 | noindex |

## SEO-06 [P1] Sitemap lists URLs that canonicalise elsewhere

- Affected URLs: 1. Clicks at stake (28 days): 410. Score: 25.1.
- Fix: List only canonical URLs in the sitemap, or fix the canonical if the page should rank.
- Done when: re-crawl shows 0 URLs with `sitemap_url_canonicalised_elsewhere`.

| URL | Clicks | Detail |
|---|---|---|
| https://trailhen.example/products/ridge-gtx | 410 | https://trailhen.example/products/ridge |

## SEO-07 [P1] Pages without an H1

- Affected URLs: 1. Clicks at stake (28 days): 410. Score: 16.7.
- Fix: Add one H1 that matches the page's main query.
- Done when: re-crawl shows 0 URLs with `missing_h1`.

| URL | Clicks | Detail |
|---|---|---|
| https://trailhen.example/products/ridge-gtx | 410 |  |

## SEO-08 [P2] Duplicate meta descriptions

- Affected URLs: 2. Clicks at stake (28 days): 1370. Score: 17.2.
- Fix: Make descriptions page-specific in the template.
- Done when: re-crawl shows 0 URLs with `duplicate_meta_description`.

| URL | Clicks | Detail |
|---|---|---|
| https://trailhen.example/products/ridge | 960 | shared with 1 other URLs |
| https://trailhen.example/products/ridge-gtx | 410 | shared with 1 other URLs |

## SEO-09 [P2] Titles too short

- Affected URLs: 1. Clicks at stake (28 days): 960. Score: 13.2.
- Fix: Add the category and one qualifier (e.g. 'Ridge wide trail running shoe').
- Done when: re-crawl shows 0 URLs with `title_too_short`.

| URL | Clicks | Detail |
|---|---|---|
| https://trailhen.example/products/ridge | 960 | Ridge |

## SEO-10 [P2] Core Web Vitals need improvement

- Affected URLs: 1. Clicks at stake (28 days): 960. Score: 13.2.
- Fix: Same as above, lower urgency.
- Done when: re-crawl shows 0 URLs with `cwv_needs_improvement`.

| URL | Clicks | Detail |
|---|---|---|
| https://trailhen.example/products/ridge | 960 | LCP 3480.0, INP 240.0, CLS 0.04. Properly size images (1450 ms); Eliminate render-blocking resources (910 ms); Reduce un |

## SEO-11 [P2] Titles too long

- Affected URLs: 1. Clicks at stake (28 days): 410. Score: 8.4.
- Fix: Trim to about 60 characters so the key words show in results.
- Done when: re-crawl shows 0 URLs with `title_too_long`.

| URL | Clicks | Detail |
|---|---|---|
| https://trailhen.example/products/ridge-gtx | 410 | 85 chars |

## SEO-12 [P2] Missing meta descriptions

- Affected URLs: 1. Clicks at stake (28 days): 0. Score: 6.6.
- Fix: Write a 120 to 155 character description that answers why click.
- Done when: re-crawl shows 0 URLs with `missing_meta_description`.

| URL | Clicks | Detail |
|---|---|---|
| https://trailhen.example/blog/flat-feet | 0 |  |

## SEO-13 [P3] Pages with several H1s

- Affected URLs: 1. Clicks at stake (28 days): 960. Score: 4.4.
- Fix: Keep one H1; demote the rest to H2.
- Done when: re-crawl shows 0 URLs with `multiple_h1`.

| URL | Clicks | Detail |
|---|---|---|
| https://trailhen.example/products/ridge | 960 | 2 h1 tags |

## SEO-14 [P3] Images without alt text

- Affected URLs: 1. Clicks at stake (28 days): 960. Score: 4.4.
- Fix: Add descriptive alt text in the template or CMS.
- Done when: re-crawl shows 0 URLs with `images_missing_alt`.

| URL | Clicks | Detail |
|---|---|---|
| https://trailhen.example/products/ridge | 960 | 1 images |

## SEO-15 [P3] Internal links go through redirects

- Affected URLs: 1. Clicks at stake (28 days): 0. Score: 3.0.
- Fix: Update internal links to the final URL; keep the redirect for external links.
- Done when: re-crawl shows 0 URLs with `internal_links_to_redirect`.

| URL | Clicks | Detail |
|---|---|---|
| https://trailhen.example/old | 0 | 1 links; point them at https://trailhen.example/old/ |
