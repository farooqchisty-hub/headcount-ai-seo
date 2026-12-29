#!/usr/bin/env python3
"""Competitor backlink gap: domains that link to 2+ competitors but not to you.

Inputs: referring-domain CSV exports, one per site, each with a `domain` column and
optional `dr`, `traffic`, `first_seen`, `link_url` columns. Works with exports from
DataForSEO Backlinks (referring_domains), Ahrefs API v3 (refdomains), Semrush, or the free
Search Console "Top linking sites" export for your own site.

Usage:
  python3 gap_analysis.py --ours ours.csv --competitor a.csv --competitor b.csv --competitor c.csv
  python3 gap_analysis.py --dry-run
Output: JSON list sorted by competitor overlap, then traffic. Also drops obvious junk:
  domains on --blocklist, link-directory patterns, and domains with traffic 0 and dr >= 40.
"""
import argparse
import csv
import json
import os
import re
import sys

JUNK = re.compile(r"(seo-?stats|webstatsdomain|site-?worth|similarsites|linkdirectory|domain-?info|whois|backlink-?checker|websiteoutlook)", re.I)


def load(path):
    with open(path, newline="") as f:
        return {re.sub(r"^www\.", "", r["domain"].strip().lower()): r for r in csv.DictReader(f) if r.get("domain")}


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def gap(ours, comps, min_overlap=2, blocklist=()):
    have = set(ours)
    counts = {}
    for name, rows in comps.items():
        for d, r in rows.items():
            if d in have or d in blocklist or JUNK.search(d):
                continue
            e = counts.setdefault(d, {"domain": d, "links_to": [], "dr": num(r.get("dr")), "traffic": num(r.get("traffic")),
                                      "sample_link": r.get("link_url")})
            e["links_to"].append(name)
    out = []
    for d, e in counts.items():
        if len(e["links_to"]) < min_overlap:
            continue
        if e["traffic"] == 0 and (e["dr"] or 0) >= 40:
            continue
        e["overlap"] = len(e["links_to"])
        out.append(e)
    out.sort(key=lambda x: (-x["overlap"], -(x["traffic"] or 0)))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ours")
    ap.add_argument("--competitor", action="append", default=[])
    ap.add_argument("--min-overlap", type=int, default=2)
    ap.add_argument("--blocklist", default="")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    fix = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples", "fixtures")
    if a.dry_run:
        a.ours = os.path.join(fix, "refdomains_ours.csv")
        a.competitor = [os.path.join(fix, "refdomains_comp_%s.csv" % x) for x in ("a", "b", "c")]
    if not (a.ours and a.competitor):
        ap.error("give --ours and at least one --competitor, or --dry-run")
    try:
        comps = {os.path.basename(p).rsplit(".", 1)[0]: load(p) for p in a.competitor}
        bl = {x.strip().lower() for x in a.blocklist.split(",") if x.strip()}
        print(json.dumps(gap(load(a.ours), comps, a.min_overlap, bl), indent=2))
    except (OSError, ValueError, KeyError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
