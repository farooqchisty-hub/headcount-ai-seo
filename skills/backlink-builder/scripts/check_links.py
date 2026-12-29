#!/usr/bin/env python3
"""Link checks with no paid API.

  verify   Is our link live on each placement page? Reports status, anchor, rel
           (follow / nofollow / sponsored / ugc), and whether the page is indexable.
  broken   Find dead outbound links on a resource or article page (broken link building).

Input for verify: CSV with columns url,target_domain (the tracker file works).
Input for broken: one or more page URLs.
Polite: 1 request per second per host, real User-Agent, honours a 10 s timeout, max 150 links per page.

Usage:
  python3 check_links.py verify --tracker links.csv
  python3 check_links.py broken --url https://example.com/resources
  python3 check_links.py --dry-run verify     # parses bundled HTML fixtures, no network
  python3 check_links.py --dry-run broken
"""
import argparse
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

UA = "Mozilla/5.0 (compatible; headcount-backlink-checker/1.0; +https://headcountai.dev)"
FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples", "fixtures")
_last = {}


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self._a, self.noindex = [], None, False

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "meta" and (d.get("name") or "").lower() == "robots" and "noindex" in (d.get("content") or "").lower():
            self.noindex = True
        if tag == "a" and d.get("href"):
            self._a = {"href": d["href"], "rel": (d.get("rel") or "").lower().split(), "text": ""}

    def handle_data(self, data):
        if self._a is not None:
            self._a["text"] += data

    def handle_endtag(self, tag):
        if tag == "a" and self._a is not None:
            self._a["text"] = " ".join(self._a["text"].split())
            self.links.append(self._a)
            self._a = None


def polite_get(url, method="GET"):
    host = urllib.parse.urlparse(url).netloc
    wait = 1.0 - (time.time() - _last.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            _last[host] = time.time()
            body = r.read(2_000_000).decode("utf-8", "replace") if method == "GET" else ""
            return r.status, body, r.headers.get("X-Robots-Tag", "")
    except urllib.error.HTTPError as e:
        _last[host] = time.time()
        return e.code, "", ""
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return "error:%s" % type(e).__name__, "", ""


def parse(html):
    p = Links()
    p.feed(html)
    return p


def verify_row(url, target, fetch):
    status, html, xrobots = fetch(url)
    if status != 200:
        return {"url": url, "status": status, "live": False, "note": "page not reachable"}
    p = parse(html)
    ours = [l for l in p.links if target in urllib.parse.urlparse(urllib.parse.urljoin(url, l["href"])).netloc]
    if not ours:
        return {"url": url, "status": 200, "live": False, "note": "link removed or never added"}
    l = ours[0]
    kind = "sponsored" if "sponsored" in l["rel"] else "nofollow" if "nofollow" in l["rel"] else "ugc" if "ugc" in l["rel"] else "follow"
    return {"url": url, "status": 200, "live": True, "anchor": l["text"], "rel": kind,
            "href": urllib.parse.urljoin(url, l["href"]), "indexable": not (p.noindex or "noindex" in xrobots.lower())}


def broken_on(url, fetch, head):
    status, html, _ = fetch(url)
    if status != 200:
        return {"page": url, "status": status, "broken": []}
    own = urllib.parse.urlparse(url).netloc
    seen, broken = set(), []
    for l in parse(html).links:
        href = urllib.parse.urljoin(url, l["href"])
        pr = urllib.parse.urlparse(href)
        if pr.scheme not in ("http", "https") or pr.netloc == own or href in seen:
            continue
        seen.add(href)
        if len(seen) > 150:
            break
        code = head(href)
        if code == 405 or code == 403:
            code = fetch(href)[0]
        if not (isinstance(code, int) and code < 400):
            broken.append({"href": href, "anchor": l["text"], "status": code})
    return {"page": url, "status": 200, "outbound_checked": len(seen), "broken": broken}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("verify")
    v.add_argument("--tracker")
    b = sub.add_parser("broken")
    b.add_argument("--url", action="append")
    a = ap.parse_args(argv)
    try:
        if a.dry_run:
            pages = json.load(open(os.path.join(FIX, "pages.json")))

            def fetch(u):
                pg = pages["pages"].get(u)
                return (200, pg, "") if pg is not None else (pages["status"].get(u, 404), "", "")

            def head(u):
                return pages["status"].get(u, 200)
            if a.cmd == "verify":
                rows = pages["tracker"]
            else:
                a.url = [pages["resource_page"]]
        else:
            def fetch(u):
                return polite_get(u)

            def head(u):
                return polite_get(u, "HEAD")[0]
            if a.cmd == "verify":
                if not a.tracker:
                    ap.error("verify needs --tracker")
                with open(a.tracker, newline="") as f:
                    rows = [r for r in csv.DictReader(f) if r.get("url")]
        if a.cmd == "verify":
            res = [verify_row(r["url"], r["target_domain"], fetch) for r in rows]
        else:
            if not a.url:
                ap.error("broken needs --url")
            res = [broken_on(u, fetch, head) for u in a.url]
        print(json.dumps(res, indent=2))
    except (OSError, ValueError, KeyError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
