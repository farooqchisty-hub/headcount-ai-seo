#!/usr/bin/env python3
"""Google Search Console helper: performance rows and URL Inspection.

Subcommands:
  pages    clicks, impressions, CTR, position by page (Search Analytics API)
  queries  same by query and page
  inspect  index status per URL (URL Inspection API; quota about 2,000 per day per property)

Endpoints:
  POST https://www.googleapis.com/webmasters/v3/sites/{siteUrl}/searchAnalytics/query
       {"startDate", "endDate", "dimensions": ["page"], "rowLimit": 25000, "startRow": 0, "type": "web"}
  POST https://searchconsole.googleapis.com/v1/urlInspection/index:inspect
       {"inspectionUrl", "siteUrl", "languageCode": "en-US"}
Auth: OAuth 2.0 bearer token in HEADCOUNT_GSC_ACCESS_TOKEN, scope
  https://www.googleapis.com/auth/webmasters.readonly
siteUrl is "sc-domain:example.com" for domain properties or "https://example.com/" for URL-prefix.
Note: the 2026 Generative AI (AI Overviews / AI Mode) report is not exposed in this API
as of Nov 2026; export it from the Search Console UI.

Usage:
  python3 gsc.py pages --site sc-domain:example.com --days 28 --out data/gsc_pages.csv
  python3 gsc.py queries --site sc-domain:example.com --start 2026-08-01 --end 2026-10-31 --out q.csv
  python3 gsc.py inspect --site sc-domain:example.com --urls urls.txt --out data/inspect.csv
  python3 gsc.py pages --site sc-domain:example.com --dry-run
  python3 gsc.py inspect --parse-fixture raw_inspect.json
"""
import argparse
import csv
import datetime as dt
import json
import os
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import die, env_key, http_json  # noqa: E402

SA = "https://www.googleapis.com/webmasters/v3/sites/%s/searchAnalytics/query"
INSPECT = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"


def dates(a):
    end = dt.date.fromisoformat(a.end) if a.end else dt.date.today() - dt.timedelta(days=3)
    start = dt.date.fromisoformat(a.start) if a.start else end - dt.timedelta(days=a.days - 1)
    return start.isoformat(), end.isoformat()


def analytics(a, dims):
    s, e = dates(a)
    url = SA % urllib.parse.quote(a.site, safe="")
    body = {"startDate": s, "endDate": e, "dimensions": dims, "rowLimit": 25000, "startRow": 0,
            "type": a.type, "dataState": "final"}
    if a.dry_run:
        print(json.dumps({"url": url, "headers": {"Authorization": "***"}, "body": body}, indent=2))
        return None
    tok = env_key("HEADCOUNT_GSC_ACCESS_TOKEN")
    rows = []
    while True:
        r = http_json(url, body, {"Authorization": "Bearer " + tok})
        batch = r.get("rows", [])
        rows += batch
        if len(batch) < body["rowLimit"]:
            break
        body["startRow"] += body["rowLimit"]
    out = []
    for r in rows:
        rec = dict(zip(dims, r["keys"]))
        rec.update({"clicks": r.get("clicks", 0), "impressions": r.get("impressions", 0),
                    "ctr": round(r.get("ctr", 0), 4), "position": round(r.get("position", 0), 1)})
        out.append(rec)
    return out


def parse_inspect(url, r):
    ir = (r.get("inspectionResult") or {}).get("indexStatusResult") or {}
    return {"url": url, "verdict": ir.get("verdict", ""), "coverage": ir.get("coverageState", ""),
            "robots": ir.get("robotsTxtState", ""), "indexing": ir.get("indexingState", ""),
            "fetch": ir.get("pageFetchState", ""), "last_crawl": ir.get("lastCrawlTime", ""),
            "google_canonical": ir.get("googleCanonical", ""), "user_canonical": ir.get("userCanonical", "")}


def inspect(a):
    if not a.urls:
        die("--urls file required")
    with open(a.urls, encoding="utf-8") as f:
        urls = [l.strip() for l in f if l.strip() and not l.startswith("#")]
    if a.dry_run:
        print(json.dumps({"url": INSPECT, "headers": {"Authorization": "***"},
                          "body": {"inspectionUrl": urls[0] if urls else "", "siteUrl": a.site,
                                   "languageCode": "en-US"}, "count": len(urls)}, indent=2))
        return None
    if len(urls) > a.max:
        die("%d URLs exceeds --max %d (daily quota is about 2,000 per property)" % (len(urls), a.max))
    tok = env_key("HEADCOUNT_GSC_ACCESS_TOKEN")
    out = []
    for u in urls:
        try:
            r = http_json(INSPECT, {"inspectionUrl": u, "siteUrl": a.site, "languageCode": "en-US"},
                          {"Authorization": "Bearer " + tok})
            out.append(parse_inspect(u, r))
        except RuntimeError as e:
            out.append({"url": u, "verdict": "ERROR", "coverage": str(e)[:160]})
        time.sleep(0.2)  # stays under 600 per minute
    return out


def write(rows, path):
    if not rows:
        print("no rows")
        return
    cols = list(rows[0].keys())
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    f = open(path, "w", newline="", encoding="utf-8") if path else sys.stdout
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    w.writerows(rows)
    if path:
        f.close()
        print("wrote %d rows to %s" % (len(rows), path))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["pages", "queries", "inspect"])
    ap.add_argument("--site", help="sc-domain:example.com or https://example.com/")
    ap.add_argument("--days", type=int, default=28)
    ap.add_argument("--start")
    ap.add_argument("--end")
    ap.add_argument("--type", default="web", help="web, image, video, news, discover, googleNews")
    ap.add_argument("--urls", help="text file, one URL per line (inspect)")
    ap.add_argument("--max", type=int, default=500, help="max URLs to inspect this run")
    ap.add_argument("--out")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--parse-fixture", help="raw JSON response to normalise (inspect or analytics)")
    a = ap.parse_args()
    if a.parse_fixture:
        with open(a.parse_fixture, encoding="utf-8") as f:
            raw = json.load(f)
        if a.cmd == "inspect":
            print(json.dumps(parse_inspect("fixture", raw), indent=2))
        else:
            dims = ["page"] if a.cmd == "pages" else ["query", "page"]
            print(json.dumps([dict(zip(dims, r["keys"]), clicks=r.get("clicks"), impressions=r.get("impressions"),
                                   position=r.get("position")) for r in raw.get("rows", [])], indent=2))
        return
    if not a.site:
        die("--site required")
    rows = inspect(a) if a.cmd == "inspect" else analytics(a, ["page"] if a.cmd == "pages" else ["query", "page"])
    if rows is not None:
        write(rows, a.out)


if __name__ == "__main__":
    main()
