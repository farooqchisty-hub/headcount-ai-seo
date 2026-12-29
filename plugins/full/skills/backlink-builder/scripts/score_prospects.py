#!/usr/bin/env python3
"""Score link prospects for relevance, real traffic and link-farm risk.

Input CSV columns (missing numbers are allowed, they lower confidence):
  domain,url,lane,topic_text,dr,organic_traffic,traffic_trend_6m,ref_domains,
  outbound_domains_on_page,write_for_us_page,sponsored_posts_90d,spam_anchor_hits,
  country_match,contact_found
  lane: mention | broken | resource | linkbait | guest | podcast | gap | journalist | image

Score 0 to 100 = relevance (35) + real traffic (25) + authority (15) + page fit (15) + reachability (10)
Link-farm flags (any 2 = reject, 1 = review):
  - organic_traffic < 500 while dr >= 40 (authority without readers)
  - traffic_trend_6m <= -0.6 (traffic collapsed, often a penalty)
  - outbound_domains_on_page > 100 on a non-resource page
  - write_for_us_page and sponsored_posts_90d >= 5 (sells posts)
  - spam_anchor_hits >= 3 (casino, loans, pills, adult anchors in outbound links)
  - ref_domains / max(organic_traffic, 1) > 2 (links far exceed audience)

Usage:
  python3 score_prospects.py prospects.csv --topics "payroll,restaurant,tips" [--min 55]
  python3 score_prospects.py --dry-run
"""
import argparse
import csv
import json
import math
import os
import re
import sys


def num(x, default=None):
    try:
        return float(x) if x not in (None, "") else default
    except ValueError:
        return default


def truthy(x):
    return str(x).strip().lower() in ("1", "true", "yes", "y")


def relevance(text, topics):
    t = (text or "").lower()
    hits = sum(1 for k in topics if k and re.search(r"\b%s\b" % re.escape(k), t))
    return round(35 * min(1.0, hits / max(2.0, len(topics) * 0.4)), 1)


def traffic_score(tr):
    if tr is None:
        return 8
    if tr <= 0:
        return 0
    return round(min(25, 25 * math.log10(tr) / 6), 1)  # 1M monthly = full marks


def authority(dr):
    if dr is None:
        return 6
    return round(min(15, dr / 80 * 15), 1)


def page_fit(lane, outbound):
    base = {"mention": 15, "broken": 13, "resource": 12, "journalist": 15, "linkbait": 11, "guest": 10,
            "podcast": 12, "gap": 9, "image": 14}.get(lane, 8)
    if outbound and outbound > 100 and lane != "resource":
        base -= 6
    return max(0, base)


def flags(r):
    f = []
    dr, tr = num(r.get("dr")), num(r.get("organic_traffic"))
    trend, out = num(r.get("traffic_trend_6m")), num(r.get("outbound_domains_on_page"))
    refd = num(r.get("ref_domains"))
    if dr is not None and tr is not None and dr >= 40 and tr < 500:
        f.append("authority without readers")
    if trend is not None and trend <= -0.6:
        f.append("traffic collapsed")
    if out is not None and out > 100 and r.get("lane") != "resource":
        f.append("too many outbound domains")
    if truthy(r.get("write_for_us_page")) and (num(r.get("sponsored_posts_90d"), 0) or 0) >= 5:
        f.append("sells guest posts")
    if (num(r.get("spam_anchor_hits"), 0) or 0) >= 3:
        f.append("spam anchors")
    if refd is not None and tr is not None and refd / max(tr, 1) > 2:
        f.append("links far exceed audience")
    return f


def score_rows(rows, topics, min_score):
    out = []
    for r in rows:
        f = flags(r)
        s = (relevance(r.get("topic_text"), topics) + traffic_score(num(r.get("organic_traffic"))) +
             authority(num(r.get("dr"))) + page_fit(r.get("lane"), num(r.get("outbound_domains_on_page"))) +
             (7 if truthy(r.get("contact_found")) else 2) + (3 if truthy(r.get("country_match")) else 0))
        s = round(s, 1)
        status = "reject" if len(f) >= 2 else "review" if f else ("pursue" if s >= min_score else "low")
        out.append({"domain": r["domain"], "url": r.get("url"), "lane": r.get("lane"), "score": s,
                    "status": status, "flags": f})
    out.sort(key=lambda x: ({"pursue": 0, "review": 1, "low": 2, "reject": 3}[x["status"]], -x["score"]))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", nargs="?")
    ap.add_argument("--topics", default="")
    ap.add_argument("--min", type=float, default=55)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.dry_run:
        a.csv = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples", "fixtures", "prospects.csv")
        a.topics = a.topics or "payroll,restaurant,tips,tip pooling,small business,wages,hospitality,labor"
    if not a.csv:
        ap.error("give a CSV or --dry-run")
    try:
        with open(a.csv, newline="") as f:
            rows = list(csv.DictReader(f))
        topics = [t.strip().lower() for t in a.topics.split(",") if t.strip()]
        print(json.dumps(score_rows(rows, topics, a.min), indent=2))
    except (OSError, ValueError, KeyError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
