# Platform fix recipes

## Shopify
- Redirects: Admin, Online Store, Navigation, URL Redirects (bulk CSV import "Redirect from,Redirect to"). Shopify auto-creates a redirect when you change a product handle if the box is ticked.
- Titles and meta: product and collection "Search engine listing" fields; templates in theme `layout/theme.liquid` using `page_title` and `page_description`.
- Canonicals: theme outputs `{{ canonical_url }}`; collection-aware product URLs (`/collections/x/products/y`) canonicalise to `/products/y`, which is correct. Do not "fix" it.
- Sitemap: auto-generated, cannot be edited; remove a URL by unpublishing or setting the page to hidden from search via the `seo.hidden` metafield.
- robots.txt: edit with `templates/robots.txt.liquid`.

## WordPress
- Redirects: the site's redirect plugin or server config (nginx `return 301`). Avoid stacking plugin and server rules (causes chains).
- Titles, meta, canonicals, sitemaps, noindex: the SEO plugin's templates and per-post settings.
- Common traps: attachment pages indexed, tag archives thin and indexed, `?replytocom` duplicates, staging noindex left on after launch ("Discourage search engines" under Settings, Reading).

## Webflow
- Redirects: Site settings, Publishing, 301 redirects (supports wildcards with capture groups).
- Canonical: Site settings, SEO, global canonical tag URL, plus per-page.
- CMS collection templates: set title and meta with collection fields so every item is unique.

## Custom / headless
- Render title, meta, canonical, H1 and main content on the server. Crawlers that do not run JavaScript, including most AI fetchers, see only server HTML.
- Keep one canonical host (https, with or without www) and 301 everything else in one hop.

## Migration checklist (run before and after)
1. Crawl old site, save pages.csv.
2. Build redirect map old to new, one hop, for every URL with clicks or backlinks.
3. After launch: crawl again, check every old URL returns 301 to a 200, inspect top 100 URLs.

## Sources
- Shopify Help Center, URL redirects and robots.txt.liquid: help.shopify.com
- Webflow University, 301 redirects: university.webflow.com
- Google Search Central, Site moves with URL changes: developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes
