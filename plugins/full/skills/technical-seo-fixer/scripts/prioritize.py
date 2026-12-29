#!/usr/bin/env python3
"""Turn crawl, Search Console and Core Web Vitals findings into ranked fix tickets.

Severity model:
  score = severity_base (1 to 10, set by issue type)
          x traffic factor  (1 + log10(1 + clicks + impressions / 20)) over the last 28 days
  Ticket priority from the summed score of all URLs with that issue:
    P0  >= 40, or a page with clicks that is broken, noindexed, blocked or unindexed (fix this week)
    P1  >= 15  (fix this sprint)
    P2  >= 5   (backlog, batch with related work)
    P3  below  (note only)
  Issues with severity_base under 4 (cosmetic) are capped at P2.
"Clicks at stake" on each ticket is the sum of 28-day clicks on affected URLs.

Inputs:
  --issues  issues.json from crawl.py                         (required)
  --gsc     CSV from gsc.py pages (page,clicks,impressions,...) (optional, strongly advised)
  --inspect CSV from gsc.py inspect                            (optional)
  --cwv     CSV from psi_crux.py                               (optional)

Usage:
  python3 prioritize.py --issues data/crawl/issues.json --gsc data/gsc_pages.csv \
      --inspect data/inspect.csv --cwv data/cwv.csv --out reports/tickets.md --csv-out reports/tickets.csv
  python3 prioritize.py --issues ../examples/example-output/crawl/issues.json --dry-run
"""
import argparse
import collections
import csv
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import die  # noqa: E402

FIX = {
    "server_error_5xx": ("Pages return server errors", "Check server logs for the URLs below; fix the error or return 404/410 if the page is gone. Re-test with curl -I."),
    "broken_4xx": ("Internal links point to missing pages", "301 each URL to the closest live page, or update the links listed in links.csv. Remove from sitemap."),
    "fetch_error": ("URLs failed to load", "Check DNS, TLS and timeouts; re-run crawl for these URLs."),
    "redirect_chain": ("Redirect chains", "Point the first URL straight at the final URL (one hop)."),
    "internal_links_to_redirect": ("Internal links go through redirects", "Update internal links to the final URL; keep the redirect for external links."),
    "noindex_in_sitemap": ("Pages in the sitemap are set to noindex", "Decide per URL: remove noindex if the page should rank, or remove it from the sitemap."),
    "noindex": ("Pages set to noindex", "Confirm each is intentional."),
    "in_sitemap_but_blocked_by_robots": ("Sitemap URLs blocked by robots.txt", "Unblock in robots.txt or drop from sitemap."),
    "missing_title": ("Pages without a title tag", "Add a unique title under 60 characters with the main query first."),
    "duplicate_title": ("Duplicate titles", "Make each title unique; template should include the product or page-specific attribute."),
    "title_too_long": ("Titles too long", "Trim to about 60 characters so the key words show in results."),
    "title_too_short": ("Titles too short", "Add the category and one qualifier (e.g. 'Ridge wide trail running shoe')."),
    "missing_meta_description": ("Missing meta descriptions", "Write a 120 to 155 character description that answers why click."),
    "duplicate_meta_description": ("Duplicate meta descriptions", "Make descriptions page-specific in the template."),
    "meta_description_too_long": ("Meta descriptions too long", "Trim to 155 characters."),
    "missing_h1": ("Pages without an H1", "Add one H1 that matches the page's main query."),
    "multiple_h1": ("Pages with several H1s", "Keep one H1; demote the rest to H2."),
    "missing_canonical": ("Missing canonical tags", "Add a self-referencing canonical to every indexable page template."),
    "canonical_cross_domain": ("Canonical points to another domain", "Fix the template; cross-domain canonicals hand rankings away."),
    "canonical_to_non_200": ("Canonical points to a broken or redirected URL", "Point canonicals at the live 200 URL."),
    "sitemap_url_canonicalised_elsewhere": ("Sitemap lists URLs that canonicalise elsewhere", "List only canonical URLs in the sitemap, or fix the canonical if the page should rank."),
    "canonical_to_other_url": ("Pages canonicalise to another URL", "Confirm intended (variants, filters)."),
    "thin_content": ("Thin pages", "Add useful content, merge into a stronger page, or noindex."),
    "deep_page": ("Pages more than 3 clicks deep", "Link from category or hub pages."),
    "orphan_in_sitemap": ("Orphan pages (in sitemap, no internal links)", "Link from relevant category, hub or related-content blocks."),
    "sitemap_url_not_200": ("Sitemap lists non-200 URLs", "Remove dead and redirected URLs from the sitemap generator."),
    "images_missing_alt": ("Images without alt text", "Add descriptive alt text in the template or CMS."),
    "slow_response": ("Slow server response", "Check caching and server time; target under 600 ms TTFB."),
    "http_links_on_https": ("Insecure http links", "Switch links to https."),
    "not_indexed": ("Google has not indexed these URLs", "Check coverage reason: improve content and internal links for 'crawled, not indexed'; fix fetch for errors."),
    "google_chose_other_canonical": ("Google picked a different canonical", "Consolidate duplicates; align canonical, internal links and sitemap on one URL."),
    "cwv_poor": ("Core Web Vitals failing (field data)", "See top_fixes from PageSpeed Insights; fix the template, not single pages."),
    "cwv_needs_improvement": ("Core Web Vitals need improvement", "Same as above, lower urgency."),
}
# A page that already earns clicks and is broken or blocked loses traffic now: always P0.
LOSING_NOW = {"broken_4xx", "server_error_5xx", "noindex_in_sitemap", "sitemap_url_not_200", "noindex",
              "canonical_cross_domain", "canonical_to_non_200", "not_indexed",
              "in_sitemap_but_blocked_by_robots", "fetch_error"}
BASE = {"not_indexed": 7, "google_chose_other_canonical": 6, "cwv_poor": 5, "cwv_needs_improvement": 3}


def norm(u):
    return (u or "").rstrip("/").lower()


def load_csv(path):
    if not path:
        return []
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--issues", required=True)
    ap.add_argument("--gsc")
    ap.add_argument("--inspect")
    ap.add_argument("--cwv")
    ap.add_argument("--out", help="markdown tickets")
    ap.add_argument("--csv-out")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(a.issues):
        die("issues file not found")
    with open(a.issues, encoding="utf-8") as f:
        issues = json.load(f)
    traffic = {}
    for r in load_csv(a.gsc):
        traffic[norm(r.get("page"))] = (float(r.get("clicks") or 0), float(r.get("impressions") or 0))
    for r in load_csv(a.inspect):
        v, cov = r.get("verdict", ""), r.get("coverage", "")
        if v in ("FAIL", "NEUTRAL") and "not indexed" in cov.lower():
            issues.append({"url": r["url"], "issue": "not_indexed", "severity_base": BASE["not_indexed"], "detail": cov})
        gc, uc = r.get("google_canonical"), r.get("user_canonical")
        if gc and uc and norm(gc) != norm(uc):
            issues.append({"url": r["url"], "issue": "google_chose_other_canonical",
                           "severity_base": BASE["google_chose_other_canonical"], "detail": "Google: %s" % gc})
    for r in load_csv(a.cwv):
        ratings = [r.get(k + "_rating") for k in ("lcp", "inp", "cls")]
        kind = "cwv_poor" if "poor" in ratings else ("cwv_needs_improvement" if "needs_improvement" in ratings else None)
        if kind:
            issues.append({"url": r["target"], "issue": kind, "severity_base": BASE[kind],
                           "detail": "LCP %s, INP %s, CLS %s. %s" % (r.get("lcp"), r.get("inp"), r.get("cls"), r.get("top_fixes", ""))})
    groups = collections.defaultdict(list)
    for i in issues:
        c, im = traffic.get(norm(i["url"]), (0.0, 0.0))
        tf = 1 + math.log10(1 + c + im / 20.0)
        i.update({"clicks": c, "impressions": im, "score": round(i["severity_base"] * tf, 2)})
        groups[i["issue"]].append(i)
    tickets = []
    for issue, items in groups.items():
        total = sum(x["score"] for x in items)
        clicks = sum(x["clicks"] for x in items)
        hot = any((x["severity_base"] >= 9 or issue in LOSING_NOW) and x["clicks"] > 0 for x in items)
        pr = "P0" if total >= 40 or hot else "P1" if total >= 15 else "P2" if total >= 5 else "P3"
        if pr in ("P0", "P1") and not hot and max(x["severity_base"] for x in items) < 4:
            pr = "P2"  # cosmetic issues never jump the queue, even on high-traffic pages
        items.sort(key=lambda x: (-x["score"], x["url"]))
        title, fix = FIX.get(issue, (issue.replace("_", " ").capitalize(), "Review."))
        tickets.append({"priority": pr, "issue": issue, "title": title, "fix": fix, "urls": len(items),
                        "clicks_at_stake": int(clicks), "score": round(total, 1), "items": items})
    tickets.sort(key=lambda t: (t["priority"], -t["score"]))
    L = ["# Technical SEO fix tickets", "",
         "%d tickets from %d findings. Traffic data: %s." % (len(tickets), len(issues), "yes" if traffic else "NO (run gsc.py pages; priorities assume zero traffic)"), ""]
    for n, t in enumerate(tickets, 1):
        L += ["## %s-%02d [%s] %s" % ("SEO", n, t["priority"], t["title"]), "",
              "- Affected URLs: %d. Clicks at stake (28 days): %d. Score: %s." % (t["urls"], t["clicks_at_stake"], t["score"]),
              "- Fix: " + t["fix"],
              "- Done when: re-crawl shows 0 URLs with `%s`." % t["issue"], "", "| URL | Clicks | Detail |", "|---|---|---|"]
        for x in t["items"][:15]:
            L.append("| %s | %d | %s |" % (x["url"], x["clicks"], (x.get("detail") or "").replace("|", "/")[:120]))
        if len(t["items"]) > 15:
            L.append("| ... %d more in CSV | | |" % (len(t["items"]) - 15))
        L.append("")
    md = "\n".join(L)
    if a.dry_run or not a.out:
        print(md)
    if not a.dry_run:
        if a.out:
            os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
            with open(a.out, "w", encoding="utf-8") as f:
                f.write(md)
        if a.csv_out:
            with open(a.csv_out, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["priority", "issue", "url", "clicks", "impressions", "score", "detail"])
                for t in tickets:
                    for x in t["items"]:
                        w.writerow([t["priority"], t["issue"], x["url"], x["clicks"], x["impressions"], x["score"], x.get("detail", "")])
        print("tickets: " + ", ".join("%s=%d" % kv for kv in sorted(collections.Counter(t["priority"] for t in tickets).items())), file=sys.stderr)


if __name__ == "__main__":
    main()
