#!/usr/bin/env python3
"""Core Web Vitals: field data from CrUX and lab data from PageSpeed Insights.

Endpoints:
  CrUX     POST https://chromeuxreport.googleapis.com/v1/records:queryRecord?key=KEY
           {"url" or "origin", "formFactor": "PHONE", "metrics": [...]}
           -> record.metrics.<metric>.percentiles.p75
  PSI      GET  https://www.googleapis.com/pagespeedonline/v5/runPagespeed
           ?url=...&strategy=mobile&category=performance&key=KEY
           -> loadingExperience.metrics (field), lighthouseResult.categories.performance.score,
              lighthouseResult.audits (opportunities with details.overallSavingsMs)
Key: HEADCOUNT_GOOGLE_API_KEY (Cloud console, enable "Chrome UX Report API" and "PageSpeed Insights API"). Free.

Thresholds (p75, Google "good" / "poor"):
  LCP  <= 2500 ms good, > 4000 poor
  INP  <= 200 ms good,  > 500 poor
  CLS  <= 0.1 good,     > 0.25 poor
Field data decides pass or fail. Lab data explains why.

Usage:
  python3 psi_crux.py --urls urls.txt --out data/cwv.csv
  python3 psi_crux.py --origin https://example.com --dry-run
  python3 psi_crux.py --parse-fixture psi raw_psi.json
  python3 psi_crux.py --parse-fixture crux raw_crux.json
"""
import argparse
import csv
import json
import os
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import die, env_key, http_json  # noqa: E402

CRUX = "https://chromeuxreport.googleapis.com/v1/records:queryRecord"
PSI = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
METRICS = ["largest_contentful_paint", "interaction_to_next_paint", "cumulative_layout_shift"]
THRESH = {"lcp": (2500, 4000), "inp": (200, 500), "cls": (0.1, 0.25)}


def rate(metric, v):
    if v is None:
        return "no_data"
    g, p = THRESH[metric]
    return "good" if v <= g else ("poor" if v > p else "needs_improvement")


def parse_crux(r):
    m = (r.get("record") or {}).get("metrics") or {}
    def p75(k):
        v = ((m.get(k) or {}).get("percentiles") or {}).get("p75")
        try:
            return float(v)
        except (TypeError, ValueError):
            return None
    out = {"lcp": p75("largest_contentful_paint"), "inp": p75("interaction_to_next_paint"),
           "cls": p75("cumulative_layout_shift")}
    for k in list(out):
        out[k + "_rating"] = rate(k, out[k])
    return out


def parse_psi(r):
    lr = r.get("lighthouseResult") or {}
    score = ((lr.get("categories") or {}).get("performance") or {}).get("score")
    opps = []
    for k, a in (lr.get("audits") or {}).items():
        sav = ((a.get("details") or {}).get("overallSavingsMs")) or 0
        if sav and sav >= 100:
            opps.append((sav, k, a.get("title", k)))
    opps.sort(reverse=True)
    fe = (r.get("loadingExperience") or {}).get("metrics") or {}
    def fp(k):
        return (fe.get(k) or {}).get("percentile")
    cls = fp("CUMULATIVE_LAYOUT_SHIFT_SCORE")
    return {"lab_score": round(score * 100) if isinstance(score, (int, float)) else None,
            "lab_lcp_ms": ((lr.get("audits") or {}).get("largest-contentful-paint") or {}).get("numericValue"),
            "field_lcp": fp("LARGEST_CONTENTFUL_PAINT_MS"), "field_inp": fp("INTERACTION_TO_NEXT_PAINT"),
            "field_cls": (cls / 100.0) if isinstance(cls, (int, float)) else None,
            "top_fixes": "; ".join("%s (%d ms)" % (t, s) for s, _, t in opps[:3])}


def crux_req(target, key, form):
    body = {"formFactor": form, "metrics": METRICS}
    body["origin" if target.rstrip("/").count("/") <= 2 else "url"] = target
    return CRUX + "?key=" + key, body


def psi_url(u, key, strategy):
    q = {"url": u, "strategy": strategy, "category": "performance"}
    if key:
        q["key"] = key
    return PSI + "?" + urllib.parse.urlencode(q)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--urls", help="file of URLs (one per line), e.g. top templates by traffic")
    ap.add_argument("--origin", help="also query origin-level CrUX")
    ap.add_argument("--strategy", default="mobile", choices=["mobile", "desktop"])
    ap.add_argument("--form-factor", default="PHONE", choices=["PHONE", "DESKTOP", "TABLET"])
    ap.add_argument("--no-psi", action="store_true", help="field data only (fast, no lab run)")
    ap.add_argument("--out")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--parse-fixture", nargs=2, metavar=("KIND", "FILE"))
    a = ap.parse_args()
    if a.parse_fixture:
        kind, path = a.parse_fixture
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        print(json.dumps(parse_crux(raw) if kind == "crux" else parse_psi(raw), indent=2))
        return
    targets = []
    if a.origin:
        targets.append(a.origin)
    if a.urls:
        with open(a.urls, encoding="utf-8") as f:
            targets += [l.strip() for l in f if l.strip() and not l.startswith("#")]
    if not targets:
        die("give --urls and/or --origin")
    if a.dry_run:
        for t in targets[:3]:
            u, b = crux_req(t, "***", a.form_factor)
            print(json.dumps({"crux": {"url": u, "body": b},
                              "psi": psi_url(t, "***", a.strategy) if not a.no_psi else None}, indent=2))
        print("# %d targets, dry run, no calls" % len(targets), file=sys.stderr)
        return
    key = env_key("HEADCOUNT_GOOGLE_API_KEY")
    rows = []
    for t in targets:
        row = {"target": t}
        try:
            u, b = crux_req(t, key, a.form_factor)
            row.update(parse_crux(http_json(u, b)))
        except RuntimeError as e:
            row["crux_error"] = "no field data" if "404" in str(e) else str(e)[:120]
        if not a.no_psi and t != a.origin:
            try:
                row.update(parse_psi(http_json(psi_url(t, key, a.strategy), timeout=180)))
            except RuntimeError as e:
                row["psi_error"] = str(e)[:120]
            time.sleep(1)
        rows.append(row)
    cols = []
    for r in rows:
        cols += [k for k in r if k not in cols]
    f = open(a.out, "w", newline="", encoding="utf-8") if a.out else sys.stdout
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    w.writerows(rows)
    if a.out:
        f.close()
        print("wrote %d rows to %s" % (len(rows), a.out))


if __name__ == "__main__":
    main()
