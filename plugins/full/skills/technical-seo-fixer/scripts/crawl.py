#!/usr/bin/env python3
"""Polite, robots-aware site crawler. Standard library only.

Crawls one host breadth-first from --start (and optionally the sitemap), up to
--max-depth and --max-pages, honouring robots.txt and Crawl-delay, so the audit sees
what Google sees. Records per
URL: status, redirect chain, response time, title, meta description, meta
robots, X-Robots-Tag, canonical, H1s, word count, internal and external links,
images without alt, hreflang count. Then derives issues.

Outputs:
  <out>/pages.csv     one row per URL
  <out>/links.csv     source,target,anchor
  <out>/issues.json   [{url, issue, severity_base, detail}]

Usage:
  python3 crawl.py --start https://example.com/ --out data/crawl
  python3 crawl.py --start https://example.com/ --sitemap https://example.com/sitemap.xml --max-pages 2000
  python3 crawl.py --start https://example.com/ --dry-run      (fetches only robots.txt, prints the plan)
Defaults: 1 request per second, one connection, a user agent that names the tool.
"""
import argparse
import collections
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import die  # noqa: E402

UA = "HeadcountSEOCrawler/1.0 (+https://headcountai.dev)"
SKIP_EXT = re.compile(r"\.(jpe?g|png|gif|webp|avif|svg|ico|pdf|zip|mp4|mov|webm|mp3|css|js|woff2?|ttf|xml|json)$", re.I)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.in_title = "", False
        self.meta_desc = None
        self.meta_robots = ""
        self.canonical = None
        self.h1s, self.in_h1 = [], False
        self.links = []
        self.cur_a = None
        self.img_no_alt = 0
        self.hreflang = 0
        self.text = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "title":
            self.in_title = True
        elif tag == "meta":
            n = a.get("name", "").lower()
            if n == "description":
                self.meta_desc = a.get("content", "")
            elif n in ("robots", "googlebot"):
                self.meta_robots += " " + a.get("content", "").lower()
        elif tag == "link":
            rel = a.get("rel", "").lower()
            if "canonical" in rel.split():
                self.canonical = a.get("href", "")
            if "alternate" in rel and a.get("hreflang"):
                self.hreflang += 1
        elif tag == "h1":
            self.in_h1 = True
            self.h1s.append("")
        elif tag == "a" and a.get("href"):
            self.cur_a = [a["href"], "", "nofollow" in a.get("rel", "").lower()]
        elif tag == "img" and not a.get("alt", "").strip():
            self.img_no_alt += 1
        elif tag in ("script", "style", "noscript"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        elif tag == "h1":
            self.in_h1 = False
        elif tag == "a" and self.cur_a:
            self.links.append(tuple(self.cur_a))
            self.cur_a = None
        elif tag in ("script", "style", "noscript") and self.skip:
            self.skip -= 1

    def handle_data(self, d):
        if self.in_title:
            self.title += d
        if self.in_h1 and self.h1s:
            self.h1s[-1] += d
        if self.cur_a is not None:
            self.cur_a[1] += d
        if not self.skip:
            self.text.append(d)


def norm(url, base=None):
    if base:
        url = urllib.parse.urljoin(base, url)
    p = urllib.parse.urlsplit(url)
    if p.scheme not in ("http", "https"):
        return None
    path = p.path or "/"
    return urllib.parse.urlunsplit((p.scheme, p.netloc.lower(), path, p.query, ""))


def fetch(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*;q=0.5"})
    t0 = time.time()
    try:
        r = OPENER.open(req, timeout=timeout)
        status, headers = r.status, r.headers
        body = r.read(3_000_000) if "html" in (headers.get("Content-Type") or "") else b""
    except urllib.error.HTTPError as e:
        status, headers, body = e.code, e.headers, b""
    except Exception as e:  # DNS, timeout, TLS
        return {"status": 0, "error": str(e)[:200], "ms": int((time.time() - t0) * 1000), "headers": {}, "body": b""}
    return {"status": status, "headers": headers, "body": body, "ms": int((time.time() - t0) * 1000), "error": ""}


def read_sitemap(url, timeout, limit=50000):
    out = []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            root = ET.fromstring(resp.read())
    except Exception:
        return out
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    if root.tag.endswith("sitemapindex"):
        for loc in root.iter(ns + "loc"):
            out += read_sitemap(loc.text.strip(), timeout, limit - len(out))
            if len(out) >= limit:
                break
    else:
        out = [l.text.strip() for l in root.iter(ns + "loc") if l.text]
    return out[:limit]


def crawl(a):
    start = norm(a.start)
    if not start:
        die("bad --start URL")
    host = urllib.parse.urlsplit(start).netloc
    origin = "%s://%s" % (urllib.parse.urlsplit(start).scheme, host)
    rp = urllib.robotparser.RobotFileParser(origin + "/robots.txt")
    robots_sitemaps = []
    try:  # fetch with our own user agent: some hosts refuse the default Python one, which reads as "block all"
        req = urllib.request.Request(origin + "/robots.txt", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=a.timeout) as r:
            lines = r.read(1_000_000).decode("utf-8", "replace").splitlines()
        rp.parse(lines)
        robots_sitemaps = [l.split(":", 1)[1].strip() for l in lines if l.lower().startswith("sitemap:")]
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            rp.disallow_all = True
        else:
            rp.allow_all = True  # 404 and friends: no robots.txt, everything allowed
    except Exception:
        rp = None
    delay = max(a.delay, float((rp.crawl_delay(UA) or 0) if rp else 0))
    sitemap_urls = []
    if a.sitemap:
        sitemap_urls = [u for u in (norm(x) for x in read_sitemap(a.sitemap, a.timeout)) if u]
    if a.dry_run:
        print(json.dumps({"start": start, "host": host, "robots_loaded": rp is not None,
                          "start_allowed": rp.can_fetch(UA, start) if rp else True,
                          "delay_seconds": delay, "max_depth": a.max_depth, "max_pages": a.max_pages,
                          "sitemap_urls": len(sitemap_urls), "user_agent": UA,
                          "robots_txt_sitemaps": robots_sitemaps}, indent=2))
        return None
    pages, links = {}, []
    q, seen = collections.deque([(start, 0)]), {start}
    for u in sitemap_urls:
        if urllib.parse.urlsplit(u).netloc == host and u not in seen:
            seen.add(u)
            q.append((u, 1))
    inlinks = collections.Counter()
    while q and len(pages) < a.max_pages:
        url, depth = q.popleft()
        robots_blocked = bool(rp and not rp.can_fetch(UA, url))
        if robots_blocked:
            pages[url] = {"url": url, "status": "blocked_by_robots", "depth": depth}
            continue
        chain, cur = [], url
        for _ in range(6):
            r = fetch(cur, a.timeout)
            time.sleep(delay)
            if r["status"] in (301, 302, 303, 307, 308) and r["headers"].get("Location"):
                nxt = norm(r["headers"]["Location"], cur)
                chain.append("%s %s" % (r["status"], cur))
                if not nxt or nxt in [c.split(" ", 1)[1] for c in chain]:
                    break
                cur = nxt
                continue
            break
        rec = {"url": url, "final_url": cur, "status": r["status"], "error": r["error"], "ms": r["ms"],
               "depth": depth, "redirects": len(chain), "chain": " > ".join(chain),
               "x_robots": (r["headers"].get("X-Robots-Tag") or "") if r["headers"] else ""}
        if robots_blocked:
            rec["robots_blocked"] = True
        if r["body"]:
            p = PageParser()
            try:
                p.feed(r["body"].decode("utf-8", "replace"))
            except Exception:
                pass
            words = len(re.findall(r"\w+", " ".join(p.text)))
            rec.update({"title": p.title.strip(), "meta_description": (p.meta_desc or "").strip(),
                        "has_meta_description": p.meta_desc is not None,
                        "meta_robots": p.meta_robots.strip(), "canonical": norm(p.canonical, cur) if p.canonical else "",
                        "h1_count": len(p.h1s), "h1": (p.h1s[0].strip() if p.h1s else ""),
                        "words": words, "img_no_alt": p.img_no_alt, "hreflang": p.hreflang})
            internal = external = 0
            for href, anchor, nofollow in p.links:
                t = norm(href, cur)
                if not t:
                    continue
                t_host = urllib.parse.urlsplit(t).netloc
                if t_host == host:
                    internal += 1
                    links.append((url, t, anchor.strip()[:80], nofollow))
                    inlinks[t] += 1
                    if t not in seen and depth + 1 <= a.max_depth and not SKIP_EXT.search(t):
                        seen.add(t)
                        q.append((t, depth + 1))
                else:
                    external += 1
                    if start.startswith("https") and t.startswith("http://"):
                        rec["insecure_links"] = rec.get("insecure_links", 0) + 1
            rec.update({"internal_links": internal, "external_links": external})
        pages[url] = rec
    a.robots_sitemaps = robots_sitemaps
    return pages, links, inlinks, set(sitemap_urls), host


def derive_issues(pages, links, inlinks, sitemap, a):
    I = []
    def add(url, issue, sev, detail=""):
        I.append({"url": url, "issue": issue, "severity_base": sev, "detail": detail})
    titles = collections.defaultdict(list)
    descs = collections.defaultdict(list)
    status_of = {u: p.get("status") for u, p in pages.items()}
    for u, p in pages.items():
        st = p.get("status")
        if st == "blocked_by_robots":
            if u in sitemap:
                add(u, "in_sitemap_but_blocked_by_robots", 9)
            continue
        if p.get("robots_blocked") and u in sitemap:
            add(u, "in_sitemap_but_blocked_by_robots", 9)
        if st == 0:
            add(u, "fetch_error", 8, p.get("error", ""))
            continue
        if isinstance(st, int) and st >= 500:
            add(u, "server_error_5xx", 10, str(st))
        elif isinstance(st, int) and st >= 400:
            add(u, "broken_4xx", 8 if inlinks[u] else 5, "%d internal links point here" % inlinks[u])
        if p.get("redirects", 0) >= 2:
            add(u, "redirect_chain", 5, p.get("chain", ""))
        if p.get("redirects", 0) >= 1 and inlinks[u]:
            add(u, "internal_links_to_redirect", 3, "%d links; point them at %s" % (inlinks[u], p.get("final_url")))
        if p.get("redirects"):
            continue
        if "title" not in p:  # not an HTML page
            continue
        noindex = "noindex" in p.get("meta_robots", "") or "noindex" in p.get("x_robots", "").lower()
        c = p.get("canonical")
        # duplicate, H1 and thin checks only count indexable pages (not noindex, not canonicalised elsewhere)
        indexable = not noindex and (not c or c == u or c == p.get("final_url"))
        if noindex:
            add(u, "noindex_in_sitemap" if u in sitemap else "noindex", 9 if u in sitemap else 2,
                p.get("meta_robots") or p.get("x_robots"))
        t = p.get("title", "")
        if not t:
            add(u, "missing_title", 7)
        else:
            if indexable:
                titles[t.lower()].append(u)
            if len(t) > 60:
                add(u, "title_too_long", 2, "%d chars" % len(t))
            elif len(t) < 15:
                add(u, "title_too_short", 3, t)
        if not p.get("has_meta_description") or not p.get("meta_description"):
            add(u, "missing_meta_description", 2)
        else:
            if indexable:
                descs[p["meta_description"].lower()].append(u)
            if len(p["meta_description"]) > 160:
                add(u, "meta_description_too_long", 1, "%d chars" % len(p["meta_description"]))
        if p.get("h1_count", 0) == 0 and indexable:
            add(u, "missing_h1", 4, "page may build its H1 with JavaScript; check in a browser" if p.get("words", 0) < a.thin_words else "")
        elif p.get("h1_count", 0) > 1:
            add(u, "multiple_h1", 1, "%d h1 tags" % p["h1_count"])
        if not c:
            add(u, "missing_canonical", 3)
        elif c != u and c != p.get("final_url"):
            cst = status_of.get(c)
            if urllib.parse.urlsplit(c).netloc != urllib.parse.urlsplit(u).netloc:
                add(u, "canonical_cross_domain", 8, c)
            elif cst not in (None, 200):
                add(u, "canonical_to_non_200", 8, "%s (%s)" % (c, cst))
            elif u in sitemap:
                add(u, "sitemap_url_canonicalised_elsewhere", 6, c)
            else:
                add(u, "canonical_to_other_url", 2, c)
        if p.get("words", 0) < a.thin_words and indexable:
            add(u, "thin_content", 3, "%d words" % p.get("words", 0))
        if p.get("depth", 0) > 3:
            add(u, "deep_page", 3, "click depth %d" % p["depth"])
        if p.get("img_no_alt"):
            add(u, "images_missing_alt", 1, "%d images" % p["img_no_alt"])
        if p.get("ms", 0) > a.slow_ms:
            add(u, "slow_response", 4, "%d ms server response" % p["ms"])
        if p.get("insecure_links"):
            add(u, "http_links_on_https", 1, "%d links" % p["insecure_links"])
    for group, sev, name in ((titles, 4, "duplicate_title"), (descs, 2, "duplicate_meta_description")):
        for _, urls in group.items():
            if len(urls) > 1:
                for u in urls:
                    add(u, name, sev, "shared with %d other URLs" % (len(urls) - 1))
    for u in sitemap:
        if u in pages and not inlinks[u] and u != norm(a.start):
            add(u, "orphan_in_sitemap", 5, "no internal links found")
        p = pages.get(u)
        if p and isinstance(p.get("status"), int) and p["status"] != 200:
            add(u, "sitemap_url_not_200", 7, str(p["status"]))
    return I


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start", required=True)
    ap.add_argument("--sitemap", help="sitemap or sitemap index URL to seed and compare")
    ap.add_argument("--max-depth", type=int, default=4)
    ap.add_argument("--max-pages", type=int, default=500)
    ap.add_argument("--delay", type=float, default=1.0, help="seconds between requests (robots Crawl-delay wins if larger)")
    ap.add_argument("--timeout", type=float, default=20)
    ap.add_argument("--thin-words", type=int, default=200)
    ap.add_argument("--slow-ms", type=int, default=1500)
    ap.add_argument("--out", default="data/crawl")
    ap.add_argument("--dry-run", action="store_true", help="read robots.txt and print the plan only")
    a = ap.parse_args()
    res = crawl(a)
    if res is None:
        return
    pages, links, inlinks, sitemap, host = res
    if not pages:
        die("nothing crawled")
    issues = derive_issues(pages, links, inlinks, sitemap, a)
    os.makedirs(a.out, exist_ok=True)
    cols = ["url", "status", "final_url", "redirects", "chain", "ms", "depth", "title", "meta_description",
            "meta_robots", "x_robots", "canonical", "h1_count", "h1", "words", "internal_links",
            "external_links", "img_no_alt", "hreflang", "error"]
    with open(os.path.join(a.out, "pages.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols + ["inlinks"], extrasaction="ignore")
        w.writeheader()
        for u, p in pages.items():
            w.writerow(dict(p, inlinks=inlinks[u]))
    with open(os.path.join(a.out, "links.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source", "target", "anchor", "nofollow"])
        w.writerows(links)
    with open(os.path.join(a.out, "issues.json"), "w", encoding="utf-8") as f:
        json.dump(issues, f, indent=2)
    c = collections.Counter(i["issue"] for i in issues)
    print("crawled %d URLs on %s, %d issues: %s" % (len(pages), host, len(issues),
                                                    ", ".join("%s=%d" % kv for kv in c.most_common())))
    if not a.sitemap and getattr(a, "robots_sitemaps", None):
        print("tip: robots.txt lists a sitemap. Add --sitemap %s to also find orphan, noindexed and "
              "redirected sitemap URLs." % a.robots_sitemaps[0])


if __name__ == "__main__":
    main()
