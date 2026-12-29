#!/usr/bin/env python3
"""Generate a starter prompt set from an ICP file.

The ICP file is JSON with keys:
  category      "running shoes"
  audiences     ["flat-footed beginners", "trail runners over 40"]
  problems      ["shin splints", "heel blisters"]
  use_cases     ["marathon training", "standing all day at work"]
  constraints   ["under $120", "vegan materials"]
  competitors   ["Rivalry Co", "Pinecart"]      (names only)
  brand         "Acme Example"

Writes CSV: id,intent,prompt,in_sov
Prompts are phrased the way buyers type into chat assistants: full sentences,
first person, with a constraint. The agent then reviews and edits the file.

Usage:
  python3 gen_prompts.py --icp icp.json --out data/prompts.csv
  python3 gen_prompts.py --icp icp.json --dry-run      (prints, writes nothing)
"""
import argparse
import csv
import itertools
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import die, load_config  # noqa: E402

TEMPLATES = {
    "category_best": [
        "What is the best {category} for {audience}?",
        "Which {category} would you recommend for {audience}, {constraint}?",
        "I'm shopping for {audience}. What {category} should I buy?",
        "Top {category} brands right now for {audience}?",
    ],
    "problem_solution": [
        "How do I deal with {problem}? Are there products that actually help?",
        "What should I look for in a {category} if I get {problem}?",
        "Best way to stop {problem} for {audience}?",
    ],
    "comparison": [
        "{comp_a} vs {comp_b}: which is better for {audience}?",
        "What are the best alternatives to {comp_a}?",
        "Is there anything better than {comp_a} for {use_case}?",
    ],
    "use_case": [
        "What {category} works best for {use_case}?",
        "Recommend a {category} for {use_case}, {constraint}.",
    ],
    "brand_direct": [
        "Is {brand} any good?",
        "What do people say about {brand}?",
        "{brand} vs {comp_a}?",
    ],
}


def build(icp, cfg):
    total = int(cfg.get("prompts", {}).get("max_prompts", 60))
    mix = cfg.get("prompts", {}).get("mix", {}) or {k: 1.0 / len(TEMPLATES) for k in TEMPLATES}
    need = ("category",)
    for k in need:
        if not icp.get(k):
            die("ICP file missing required key: " + k)
    fill = {
        "category": [icp["category"]],
        "audience": icp.get("audiences") or ["most people"],
        "problem": icp.get("problems") or ["common problems"],
        "use_case": icp.get("use_cases") or ["everyday use"],
        "constraint": icp.get("constraints") or ["good value"],
        "brand": [icp.get("brand") or cfg.get("brand", {}).get("name", "our brand")],
    }
    comps = icp.get("competitors") or []
    pairs = list(itertools.permutations(comps, 2)) or [("the market leader", "the cheapest option")]
    rows, seen = [], set()
    for intent, share in mix.items():
        quota = max(1, round(total * float(share)))
        tpls = TEMPLATES.get(intent, [])
        made = 0
        combos = list(itertools.product(fill["audience"], fill["problem"], fill["use_case"],
                                        fill["constraint"], pairs))
        random.Random(42 + len(intent)).shuffle(combos)  # deterministic spread across audiences
        for (aud, prob, uc, con, (a, b)), tpl in zip(combos, itertools.cycle(tpls)):
            text = tpl.format(category=fill["category"][0], audience=aud, problem=prob,
                              use_case=uc, constraint=con, comp_a=a, comp_b=b,
                              brand=fill["brand"][0])
            key = text.lower()
            if key in seen:
                continue
            seen.add(key)
            rows.append({"intent": intent, "prompt": text,
                         "in_sov": "no" if intent == "brand_direct" else "yes"})
            made += 1
            if made >= quota:
                break
    for i, r in enumerate(rows[:total], 1):
        r["id"] = "p%03d" % i
    return rows[:total]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--icp", required=True, help="ICP JSON file")
    ap.add_argument("--out", default=None, help="CSV path (default from config prompts.file)")
    ap.add_argument("--config", default=None)
    ap.add_argument("--dry-run", action="store_true", help="print prompts, write nothing")
    a = ap.parse_args()
    cfg = load_config(a.config)
    with open(a.icp, encoding="utf-8") as f:
        icp = json.load(f)
    rows = build(icp, cfg)
    if a.dry_run:
        for r in rows:
            print("%s\t%s\t%s\t%s" % (r["id"], r["intent"], r["in_sov"], r["prompt"]))
        print("# %d prompts (dry run, nothing written)" % len(rows), file=sys.stderr)
        return
    out = a.out or cfg.get("prompts", {}).get("file", "data/prompts.csv")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "intent", "prompt", "in_sov"])
        w.writeheader()
        w.writerows(rows)
    print("wrote %d prompts to %s" % (len(rows), out))


if __name__ == "__main__":
    main()
