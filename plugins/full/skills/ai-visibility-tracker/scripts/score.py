#!/usr/bin/env python3
"""Score a run: mentions, rank position, sentiment, citations, share of voice,
variance across samples, and week-over-week change.

Input: JSONL written by run_prompts.py (one record per call).
Output: summary JSON (stdout or --json-out) and a markdown report (--report-out).
Also writes --gaps-out: URLs cited in answers where the brand was absent,
the list of pages to work on.

Definitions (per provider, only prompts with in_sov=yes):
  mention_rate   answers naming the brand / answers
  top_n_rate     answers with the brand among the first N tracked names / answers
  sov            brand mentions / all tracked-entity mentions (each entity counted once per answer)
  cite_rate      answers citing an owned domain / answers
  avg_position   mean rank of the brand among tracked names, when mentioned (1 = first)
  unstable_cells prompt x provider cells where the brand shows in some samples but not all
Mention rate carries a 95% Wilson interval so small moves are not over-read.

Usage:
  python3 score.py --run data/runs/2026-W46.jsonl --previous data/runs/2026-W45.jsonl \
      --report-out reports/2026-W46.md --gaps-out data/gaps/2026-W46.json
  python3 score.py --run ../examples/fixtures/run_week2.jsonl --dry-run
"""
import argparse
import collections
import json
import math
import os
import re
import sys
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import die, load_config  # noqa: E402

POS = ["best", "great", "excellent", "recommend", "top pick", "reliable", "favorite", "favourite",
       "standout", "love", "praised", "well reviewed", "high quality", "worth it", "solid", "trusted"]
NEG = ["avoid", "complaint", "complaints", "poor", "worse", "worst", "overpriced", "issues",
       "problem with", "problems with", "not recommended", "cheaply made", "returns", "scam",
       "mixed reviews", "disappointing", "falls apart", "lawsuit", "recall"]


def entity_patterns(cfg):
    ents = collections.OrderedDict()
    b = cfg.get("brand", {})
    names = [b.get("name", "")] + list(b.get("aliases") or []) + list(b.get("domains") or [])
    ents["__brand__"] = [n for n in names if n]
    for c in cfg.get("competitors") or []:
        parts = [p.strip() for p in str(c).split("|") if p.strip()]
        if parts:
            ents[parts[0]] = parts
    pats = {}
    for k, names in ents.items():
        alts = sorted(set(names), key=len, reverse=True)
        pats[k] = re.compile(r"(?<![\w-])(" + "|".join(re.escape(n) for n in alts) + r")(?![\w-])", re.I)
    return pats


def domain(u):
    try:
        d = urlparse(u).netloc.lower()
    except ValueError:
        return ""
    return d[4:] if d.startswith("www.") else d


def cite_domain(c):
    d = domain(c.get("url", ""))
    title = (c.get("title") or "").strip().lower()
    # Gemini grounding uses redirect URLs; the title holds the real domain
    if "vertexaisearch" in d:
        return title[4:] if title.startswith("www.") else title
    return d


def sentiment(text, idx, window):
    seg = text[max(0, idx - window // 2): idx + window // 2].lower()
    p = sum(seg.count(w) for w in POS)
    n = sum(seg.count(w) for w in NEG)
    if p == n:
        return "neutral"
    return "positive" if p > n else "negative"


def analyse(rec, pats, cfg):
    text = rec.get("text") or ""
    first = {}
    for k, pat in pats.items():
        m = pat.search(text)
        if m:
            first[k] = m.start()
    order = sorted(first, key=first.get)
    owned = [d.lower() for d in cfg.get("brand", {}).get("domains") or []]
    cited = [cite_domain(c) for c in rec.get("citations") or []]
    out = {
        "mentioned": "__brand__" in first,
        "position": order.index("__brand__") + 1 if "__brand__" in first else None,
        "entities": order,
        "sentiment": sentiment(text, first["__brand__"], int(cfg.get("scoring", {}).get(
            "sentiment_window_chars", 220))) if "__brand__" in first else None,
        "cited_owned": any(any(cd == o or cd.endswith("." + o) for o in owned) for cd in cited),
        "cited_domains": cited,
    }
    return out


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - r) / den), min(1.0, (c + r) / den))


def load(path):
    if not os.path.exists(path):
        die("run file not found: " + path)
    rows = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                die("bad JSON on line %d of %s" % (i, path))
    return rows


def score(rows, cfg):
    pats = entity_patterns(cfg)
    top_n = int(cfg.get("scoring", {}).get("top_n_counts_as_recommended", 3))
    unstable_t = float(cfg.get("scoring", {}).get("high_variance_threshold", 0.34))
    prov = collections.defaultdict(lambda: collections.Counter())
    pos_sum = collections.defaultdict(float)
    sent = collections.defaultdict(collections.Counter)
    ent_mentions = collections.defaultdict(collections.Counter)
    cells = collections.defaultdict(list)
    prompt_hits = collections.defaultdict(lambda: collections.defaultdict(list))
    gaps = collections.defaultdict(lambda: {"count": 0, "providers": set(), "prompts": set(), "titles": set()})
    brand_direct = collections.Counter()
    errors = 0
    for r in rows:
        if r.get("error"):
            errors += 1
            continue
        a = analyse(r, pats, cfg)
        p = r["provider"]
        if r.get("in_sov", "yes") != "yes":
            brand_direct[a["sentiment"] or "not_mentioned"] += 1
            continue
        c = prov[p]
        c["answers"] += 1
        c["mentioned"] += a["mentioned"]
        c["cited_owned"] += a["cited_owned"]
        if a["mentioned"]:
            pos_sum[p] += a["position"]
            sent[p][a["sentiment"]] += 1
            if a["position"] <= top_n:
                c["top_n"] += 1
        for e in a["entities"]:
            ent_mentions[p][e] += 1
        cells[(r["prompt_id"], p)].append(a["mentioned"])
        prompt_hits[r["prompt_id"]][p].append(a["mentioned"])
        if not a["mentioned"]:
            for cobj, cd in zip(r.get("citations") or [], a["cited_domains"]):
                u = cobj.get("url") or ""
                redirect = "vertexaisearch" in domain(u)
                if redirect:
                    # Gemini hides the page behind a redirect; group by domain, resolve later
                    u = "https://%s/" % cd if cd else ""
                g = gaps[u]
                g["redirect"] = redirect
                g["count"] += 1
                g["providers"].add(p)
                g["prompts"].add(r["prompt_id"])
                g["domain"] = cd
                if cobj.get("title"):
                    g["titles"].add(cobj["title"])
    by_provider = {}
    for p, c in prov.items():
        n = c["answers"]
        total_ent = sum(ent_mentions[p].values())
        lo, hi = wilson(c["mentioned"], n)
        cl = [v for (pid, pp), v in cells.items() if pp == p]
        unstable = sum(1 for v in cl if 0 < sum(v) < len(v))
        competitors = {k: round(100.0 * v / total_ent, 1) for k, v in ent_mentions[p].items()
                       if k != "__brand__" and total_ent}
        by_provider[p] = {
            "answers": n,
            "mention_rate": round(100.0 * c["mentioned"] / n, 1) if n else 0.0,
            "mention_rate_ci95": [round(100 * lo, 1), round(100 * hi, 1)],
            "top_n_rate": round(100.0 * c["top_n"] / n, 1) if n else 0.0,
            "sov": round(100.0 * ent_mentions[p]["__brand__"] / total_ent, 1) if total_ent else 0.0,
            "competitor_sov": dict(sorted(competitors.items(), key=lambda x: -x[1])),
            "cite_rate": round(100.0 * c["cited_owned"] / n, 1) if n else 0.0,
            "avg_position": round(pos_sum[p] / c["mentioned"], 2) if c["mentioned"] else None,
            "sentiment": dict(sent[p]),
            "cells": len(cl),
            "unstable_cells": unstable,
            "unstable_share": round(unstable / len(cl), 2) if cl else 0.0,
        }
    all_ans = sum(v["answers"] for v in by_provider.values())
    overall = {
        "answers": all_ans,
        "mention_rate": round(sum(v["mention_rate"] * v["answers"] for v in by_provider.values())
                              / all_ans, 1) if all_ans else 0.0,
        "sov": round(sum(v["sov"] for v in by_provider.values()) / len(by_provider), 1) if by_provider else 0.0,
        "errors": errors,
    }
    prompt_table = {}
    for pid, d in prompt_hits.items():
        prompt_table[pid] = {p: "%d/%d" % (sum(v), len(v)) for p, v in d.items()}
    gap_list = sorted(({"url": u, "domain": g["domain"], "citations": g["count"],
                        "providers": sorted(g["providers"]), "prompts": sorted(g["prompts"]),
                        "title": sorted(g["titles"])[0] if g["titles"] else "",
                        "domain_only": g.get("redirect", False)}
                       for u, g in gaps.items() if u), key=lambda x: (-x["citations"], x["url"]))
    return {"overall": overall, "by_provider": by_provider, "prompts": prompt_table,
            "brand_direct_sentiment": dict(brand_direct), "gaps": gap_list,
            "unstable_threshold": unstable_t}


def diff(cur, prev, cfg):
    sig = float(cfg.get("scoring", {}).get("significant_change_pts", 8))
    out = {"providers": {}, "gained_prompts": [], "lost_prompts": []}
    for p, v in cur["by_provider"].items():
        pv = prev["by_provider"].get(p)
        if not pv:
            continue
        d_sov = round(v["sov"] - pv["sov"], 1)
        d_mr = round(v["mention_rate"] - pv["mention_rate"], 1)
        lo, hi = v["mention_rate_ci95"]
        out["providers"][p] = {"sov_delta": d_sov, "mention_rate_delta": d_mr,
                               "significant": abs(d_sov) >= sig and not (lo <= pv["mention_rate"] <= hi)}
    def any_hit(cell):
        return any(int(x.split("/")[0]) > 0 for x in cell.values())
    for pid, cell in cur["prompts"].items():
        pc = prev["prompts"].get(pid)
        if pc is None:
            continue
        if any_hit(cell) and not any_hit(pc):
            out["gained_prompts"].append(pid)
        if not any_hit(cell) and any_hit(pc):
            out["lost_prompts"].append(pid)
    return out


def report_md(run_id, s, d, cfg, prompt_text):
    brand = cfg.get("brand", {}).get("name", "Brand")
    L = ["# AI visibility report: %s, %s" % (brand, run_id), ""]
    o = s["overall"]
    L.append("Answers scored: %d. Errors skipped: %d. Overall mention rate %.1f%%, average share of voice %.1f%%."
             % (o["answers"], o["errors"], o["mention_rate"], o["sov"]))
    L += ["", "## By model", "",
          "| Model | Mention rate (95% range) | Top-3 rate | Share of voice | Cited own site | Avg position | Unstable prompts |",
          "|---|---|---|---|---|---|---|"]
    for p, v in sorted(s["by_provider"].items()):
        L.append("| %s | %.1f%% (%.0f to %.0f) | %.1f%% | %.1f%% | %.1f%% | %s | %d of %d |" % (
            p, v["mention_rate"], v["mention_rate_ci95"][0], v["mention_rate_ci95"][1], v["top_n_rate"],
            v["sov"], v["cite_rate"], v["avg_position"] if v["avg_position"] else "n/a",
            v["unstable_cells"], v["cells"]))
    if d:
        L += ["", "## Week over week", ""]
        for p, v in sorted(d["providers"].items()):
            flag = " (real move)" if v["significant"] else " (inside normal variance)"
            L.append("- %s: share of voice %+.1f pts, mention rate %+.1f pts%s" % (
                p, v["sov_delta"], v["mention_rate_delta"], flag))
        if d["gained_prompts"]:
            L.append("- Newly winning prompts: " + "; ".join(
                "%s \"%s\"" % (x, prompt_text.get(x, "")) for x in d["gained_prompts"]))
        if d["lost_prompts"]:
            L.append("- Lost prompts: " + "; ".join(
                "%s \"%s\"" % (x, prompt_text.get(x, "")) for x in d["lost_prompts"]))
    L += ["", "## Who wins instead", ""]
    for p, v in sorted(s["by_provider"].items()):
        top = list(v["competitor_sov"].items())[:3]
        L.append("- %s: " % p + (", ".join("%s %.1f%%" % t for t in top) or "no tracked competitors named"))
    L += ["", "## Top cited pages where you are absent", ""]
    for g in s["gaps"][:10]:
        L.append("- %s (%d citations, %s)" % (g["url"], g["citations"], ", ".join(g["providers"])))
    L += ["", "## Variance note", "",
          "A prompt is unstable when the brand appears in some samples but not all. "
          "Treat any single-week move inside the 95%% range as noise. "
          "Unstable share above %.0f%% means the engine has not settled on an answer: content work here moves fastest."
          % (100 * s["unstable_threshold"])]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True, help="JSONL from run_prompts.py")
    ap.add_argument("--previous", help="last week's JSONL for the diff")
    ap.add_argument("--config", default=None)
    ap.add_argument("--json-out")
    ap.add_argument("--report-out")
    ap.add_argument("--gaps-out")
    ap.add_argument("--dry-run", action="store_true", help="score and print the report, write nothing")
    a = ap.parse_args()
    cfg = load_config(a.config)
    rows = load(a.run)
    if not rows:
        die("run file is empty")
    s = score(rows, cfg)
    d = diff(s, score(load(a.previous), cfg), cfg) if a.previous else None
    run_id = rows[0].get("run_id", os.path.basename(a.run))
    prompt_text = {r["prompt_id"]: r.get("prompt", "") for r in rows}
    md = report_md(run_id, s, d, cfg, prompt_text)
    result = {"run_id": run_id, "score": s, "diff": d}
    if a.dry_run:
        print(md)
        return
    for path, content in ((a.json_out, json.dumps(result, indent=2)), (a.report_out, md),
                          (a.gaps_out, json.dumps({"run_id": run_id, "gaps": s["gaps"]}, indent=2))):
        if path:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
    if not a.json_out:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
