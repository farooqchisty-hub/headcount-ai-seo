#!/usr/bin/env python3
"""Triage journalist and expert requests (Qwoted, Featured, HARO by Featured, Source of Sources,
MentionMatch / Help a B2B Writer, SourceBottle, #journorequest) against your expertise.

Score 0 to 100 = topic fit (40) + outlet quality (25) + deadline feasibility (15)
               + link likelihood (10) + competition (10)
Action: answer_now (score >= 70 and deadline within 24 h), answer_today (>= 55),
        maybe (40 to 54, only if quota left), skip (< 40 or hard fail).
Hard fails: requires credentials you do not have, paid placement, "pay to be featured",
            topic outside every expert's scope, deadline passed, anonymous outlet with no site.
Paid placements are always skipped.

Input JSON: {"now": "2026-11-11T08:00:00Z", "experts": [...], "requests": [...]}  (see fixtures)
Usage:
  python3 triage_requests.py requests.json
  python3 triage_requests.py --dry-run
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone

PAID = re.compile(r"\b(sponsored|pay(ment)? to be|fee to|paid placement|advertorial|contribution fee|pay for inclusion)\b", re.I)
# Rough link likelihood by platform/outlet type: share of placements that carry a followed or nofollow link.
LINK_PRIOR = {"qwoted": 0.6, "featured": 0.7, "haro": 0.5, "source_of_sources": 0.5, "mentionmatch": 0.75,
              "sourcebottle": 0.5, "journorequest": 0.45, "other": 0.4}


def parse(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def words(t):
    return set(re.findall(r"[a-z][a-z0-9+\-]{2,}", t.lower()))


def topic_fit(req, experts):
    q = words(req["query"] + " " + req.get("title", ""))
    best, who, best_hits = 0.0, None, 0
    for e in experts:
        kw = set(k.lower() for k in e["topics"])
        multi = [k for k in kw if " " in k]
        single = {k for k in kw if " " not in k}
        hits = len(q & single) + sum(2 for m in multi if m in (req["query"] + " " + req.get("title", "")).lower())
        text = (req["query"] + " " + req.get("title", "")).lower()
        hits += sum(2 for c in e.get("credentials", []) if re.search(r"\b%ss?\b" % re.escape(c.lower()), text))
        if any(x.lower() in req["query"].lower() for x in e.get("exclude", [])):
            continue
        if hits > best_hits:
            best_hits, best, who = hits, min(1.0, hits / 3.0), e["name"]
    return round(40 * best, 1), who


def outlet_quality(req):
    dr = req.get("outlet_dr") or 0
    traffic = req.get("outlet_monthly_traffic") or 0
    s = 0
    s += 12 if dr >= 70 else 9 if dr >= 50 else 6 if dr >= 30 else 2
    s += 13 if traffic >= 1_000_000 else 10 if traffic >= 100_000 else 6 if traffic >= 10_000 else 1
    return s


def deadline_score(req, now):
    if not req.get("deadline"):
        return 8, None
    hrs = (parse(req["deadline"]) - now).total_seconds() / 3600
    if hrs <= 0:
        return -1, hrs
    if hrs < 2:
        return 6, hrs
    if hrs <= 24:
        return 15, hrs
    return 11, hrs


def triage(data):
    now = parse(data["now"]) if data.get("now") else datetime.now(timezone.utc)
    out = []
    for r in data["requests"]:
        reasons = []
        fit, expert = topic_fit(r, data["experts"])
        oq = outlet_quality(r)
        ds, hrs = deadline_score(r, now)
        link = round(10 * LINK_PRIOR.get(r.get("platform", "other"), 0.4), 1)
        replies = r.get("responses_so_far")
        comp = 10 if replies is None else 10 if replies < 10 else 6 if replies < 40 else 2
        hard = None
        if ds < 0:
            hard = "deadline passed"
        elif PAID.search(r["query"]):
            hard = "paid placement"
        elif r.get("requires") and not set(r["requires"]) <= set(data.get("credentials", [])):
            hard = "requires %s" % ", ".join(sorted(set(r["requires"]) - set(data.get("credentials", []))))
        elif fit == 0:
            hard = "outside expertise"
        elif not r.get("outlet_url"):
            hard = "anonymous outlet"
        score = 0 if hard else round(fit + oq + ds + link + comp, 1)
        if hard:
            action = "skip"
            reasons.append(hard)
        elif score >= 70 and hrs is not None and hrs <= 24:
            action = "answer_now"
        elif score >= 55:
            action = "answer_today"
        elif score >= 40:
            action = "maybe"
        else:
            action = "skip"
        out.append({"id": r["id"], "platform": r.get("platform"), "outlet": r.get("outlet"), "title": r.get("title"),
                    "score": score, "action": action, "expert": expert, "hours_left": round(hrs, 1) if hrs else hrs,
                    "parts": {"fit": fit, "outlet": oq, "deadline": max(ds, 0), "link": link, "competition": comp},
                    "reasons": reasons, "word_limit": r.get("word_limit")})
    order = {"answer_now": 0, "answer_today": 1, "maybe": 2, "skip": 3}
    out.sort(key=lambda x: (order[x["action"]], -x["score"]))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("requests", nargs="?")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.dry_run:
        a.requests = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples", "fixtures", "requests.json")
    if not a.requests:
        ap.error("give a requests file or --dry-run")
    try:
        with open(a.requests) as f:
            print(json.dumps(triage(json.load(f)), indent=2))
    except (OSError, ValueError, KeyError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
