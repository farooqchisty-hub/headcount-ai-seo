---
name: technical-seo-fixer
description: "Finds technical problems stopping pages from ranking (broken links, noindex, canonicals, indexing, Core Web Vitals), ranks them by traffic at stake, and ships fixes. Use monthly or when traffic drops."
---

# Technical SEO Fixer

**Outcome:** Ranking blockers found, ranked by the traffic they cost, and fixed through pull requests or ready-to-build dev tickets.
**Shift:** Monthly full crawl, weekly quick check on top-traffic URLs, and on demand after deploys, migrations or a traffic drop.

## Before you start
- Run scripts with `python3` (on Windows `py -3`), from this skill's folder.
- Ask which site to check, what platform it runs on (Shopify, WordPress, Webflow, custom), and whether there is a repo for pull requests. That sets `output.mode`.
- Fill `site.*` in config.yaml. The default crawl rate is 1 request a second.
- Run `python3 scripts/check_setup.py`. The crawler needs no key. HEADCOUNT_GSC_ACCESS_TOKEN (traffic, indexing) and HEADCOUNT_GOOGLE_API_KEY (CrUX, PageSpeed) are optional; without traffic data, say in the report that priorities ignore traffic.

## Workflow

### Step 1: Crawl
1. `python3 scripts/crawl.py --start <start_url> --dry-run` to confirm robots.txt loaded and the start URL is allowed. The crawl honours robots.txt, so it sees what Google sees.
2. `python3 scripts/crawl.py --start <start_url> --sitemap <sitemap_url> --max-pages <n> --out data/crawl-<date>`
3. Check the summary line. If more than 20% of URLs are `fetch_error` or 403, the site is blocking the crawler: re-run with a longer `--delay`, or ask the site owner to allow `HeadcountSEOCrawler` in the CDN. Do not try to get around the block.
4. If the site renders content with JavaScript only (titles or H1 empty on most pages but visible in a browser), flag it as the first finding: search and AI crawlers that do not run JavaScript see an empty page.

### Step 2: Pull traffic and index status
1. `python3 scripts/gsc.py pages --site <gsc_property> --days 28 --out data/gsc_pages-<date>.csv`
2. Build the inspection list: top 100 URLs by clicks, every URL crawled in the last 30 days that has 0 impressions, and a 50-URL random sample of the sitemap. Cap at `inspection.max_urls_per_run`.
3. `python3 scripts/gsc.py inspect --site <gsc_property> --urls data/inspect_list.txt --out data/inspect-<date>.csv`
4. Read coverage states: "Crawled, currently not indexed" means Google saw it and judged it not worth indexing (content or internal links problem). "Discovered, currently not indexed" means crawl budget or no links. "Duplicate, Google chose different canonical" means duplicate consolidation is off. "Blocked by robots.txt" or "Excluded by noindex" on pages that should rank is a P0.

### Step 3: Core Web Vitals
1. Pick `cwv.sample_per_template` URLs per template (home, category, product, article), favouring the highest traffic.
2. `python3 scripts/psi_crux.py --origin <origin> --urls data/cwv_urls.txt --out data/cwv-<date>.csv`
3. Field data (CrUX p75) decides pass or fail. Lab data (PageSpeed) explains why. If CrUX returns no data the page has too little Chrome traffic; use the origin result.
4. Fix at template level: one template fix moves thousands of pages.

### Step 4: Prioritise
1. `python3 scripts/prioritize.py --issues data/crawl-<date>/issues.json --gsc data/gsc_pages-<date>.csv --inspect data/inspect-<date>.csv --cwv data/cwv-<date>.csv --out reports/tickets-<date>.md --csv-out reports/tickets-<date>.csv`
2. Severity model (references/severity-model.md): base severity per issue x traffic factor; any page that earns clicks and is broken, noindexed, blocked or unindexed is P0; cosmetic issues never rise above P2.
3. Review the top 10 tickets yourself. Remove false positives (intentional noindex on account pages, canonicals on filter URLs). Note each removal.

### Step 5: Diagnose root causes
For each P0 and P1 ticket, find the template or setting that causes it, not just the URLs:
- Many duplicate titles: title template missing a variable.
- Many sitemap URLs canonicalised elsewhere: sitemap generator lists variant URLs.
- Orphans: category pages paginate without links, or products removed from navigation.
- 404s with clicks: deleted products without redirects. Map each to the closest live page.
Write the root cause into the ticket.

### Step 6: Produce the fix
- **Ticket mode:** fill templates/dev-ticket.md per ticket: problem in one sentence, affected URLs, root cause, exact fix, acceptance test, clicks at stake.
- **Pull request mode** (repo available): make the smallest change that fixes the root cause, at most `output.max_pr_files` files. Common fixes: redirect map entries, template title or canonical tags, sitemap generator filters, robots.txt lines, internal link blocks. Use templates/pr-description.md. Run the site's own tests and build if present.
- **Platform cases:** Shopify: redirects via Admin URL redirects (CSV import), titles via theme Liquid. WordPress: redirects via the site's redirect plugin or server config, titles via the SEO plugin template. Webflow: 301 redirects in site settings, canonical in page settings. Give the exact menu path in the ticket.

### Step 7: Approval
Show the user the ticket list sorted by priority with clicks at stake. Wait for a yes before creating GitHub issues or opening PRs. PRs go on a branch; never push to the default branch or change production directly.

### Step 8: Verify
1. After the fix ships, re-run `crawl.py` on the affected URLs only and re-inspect them in GSC.
2. A ticket closes when the re-crawl shows 0 URLs with the issue and, for indexing tickets, GSC inspection shows "Submitted and indexed" (allow 2 to 4 weeks).
3. Record before and after clicks for the affected URLs 28 days later.

## Quality gates
- Crawl ran at the configured rate (default 1 request a second).
- Every P0 has a root cause and an acceptance test.
- No ticket lists an intentional noindex (cart, account, search, thank-you pages).
- PRs touch at most `output.max_pr_files` files and pass the repo's build.
- Report states plainly when traffic data was missing.

## Human checkpoints
- Before crawling: user confirms the site and the crawl rate.
- Before opening any PR or GitHub issue: user says yes.
- Robots.txt, redirect and canonical changes: reviewed by a human before merge.
- These approvals always stay with the user.

## Outputs
- `data/crawl-<date>/pages.csv`, `links.csv`, `issues.json`
- `data/gsc_pages-<date>.csv`, `data/inspect-<date>.csv`, `data/cwv-<date>.csv`
- `reports/tickets-<date>.md` and `.csv`
- `reports/audit-<date>.md` (templates/audit-summary.md)
- PR branches named `seo-fix/<ticket-id>-<slug>`

## Log
Append to ./logs/technical-seo-fixer.md:
```
## 2026-11-12
- Crawled 9 URLs (fixture site), 16 crawl issues + 2 GSC + 1 CWV
- Tickets: P0=3 (404 with 35 clicks/28d, sitemap non-200, crawled not indexed), P1=4, P2=5, P3=3
- Shipped: none yet; awaiting approval for redirect map PR
- Next: re-inspect orphan page after internal links added
```
