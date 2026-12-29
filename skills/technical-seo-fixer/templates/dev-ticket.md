# {ID} [{P0|P1|P2}] {one-line problem}

**Clicks at stake (28 days):** {n}  |  **Affected URLs:** {n}  |  **Template:** {product/category/article/global}

## Problem
{One sentence a developer understands without SEO background.}

## Root cause
{The template, setting or generator that produces it.}

## Fix
{Exact change: file and line, admin menu path, or redirect rows. Code snippet if short.}

## Acceptance test
- [ ] `python3 scripts/crawl.py --start {url} --max-pages 50` shows 0 `{issue}` for these URLs
- [ ] {for indexing issues} GSC URL Inspection shows "Submitted and indexed" within 4 weeks
- [ ] No new 4xx or redirect chains introduced (compare issues.json before and after)

## Affected URLs
{table from tickets.csv, top 15}
