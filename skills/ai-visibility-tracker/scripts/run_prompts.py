#!/usr/bin/env python3
"""Run the prompt set across AI answer engines with web search on, N samples each.

Providers and request shapes (checked against vendor docs, Nov 2026):
  openai      POST https://api.openai.com/v1/responses
              {"model", "input", "tools": [{"type": "web_search"}]}
              answer: output[type=message].content[type=output_text].text
              citations: .annotations[type=url_citation].url
  anthropic   POST https://api.anthropic.com/v1/messages  (x-api-key, anthropic-version)
              tools: [{"type": "web_search_20250305", "name": "web_search", "max_uses": 5}]
              answer: content[type=text].text, citations: text.citations[].url,
              sources: web_search_tool_result.content[].url, handles stop_reason pause_turn
  perplexity  POST https://api.perplexity.ai/v1/agent  (Bearer)
              {"input", "effort"} or {"model", "tools": [{"type": "web_search"}], "max_output_tokens"}
              answer: output[type=message].content[].text, citations: annotations[].url,
              sources: output[type=search_results].results[].url
              (Sonar chat completions support ended 27 Sep 2026, so the Agent API is used.)
  gemini      POST https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent
              header x-goog-api-key, tools: [{"googleSearch": {}}]
              answer: candidates[0].content.parts[].text
              citations: candidates[0].groundingMetadata.groundingChunks[].web.{uri,title}
              (uri is often a Google redirect; title usually holds the source domain)

Writes one JSONL line per call to <output.dir>/<run_id>.jsonl:
  {run_id, ts, provider, model, prompt_id, intent, in_sov, prompt, sample,
   text, citations:[{url,title}], sources:[url], error}

Usage:
  python3 run_prompts.py --dry-run                       show request shapes + cost, no calls
  python3 run_prompts.py --run-id 2026-W46               real run (needs keys, costs money)
  python3 run_prompts.py --parse-fixture openai raw.json normalise a saved raw response
  python3 run_prompts.py --providers openai,gemini --limit 5
Keys: HEADCOUNT_OPENAI_API_KEY, HEADCOUNT_ANTHROPIC_API_KEY, HEADCOUNT_PERPLEXITY_API_KEY, HEADCOUNT_GEMINI_API_KEY
"""
import argparse
import csv
import datetime as dt
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import die, http_json, load_config, redact  # noqa: E402

KEY_ENV = {"openai": "HEADCOUNT_OPENAI_API_KEY", "anthropic": "HEADCOUNT_ANTHROPIC_API_KEY",
           "perplexity": "HEADCOUNT_PERPLEXITY_API_KEY", "gemini": "HEADCOUNT_GEMINI_API_KEY"}

# Empty by default so answers match what a normal user sees. Set run.system_hint in config to override.
SYSTEM_HINT = ""


def _with_hint(body, field):
    if SYSTEM_HINT:
        body[field] = {"parts": [{"text": SYSTEM_HINT}]} if field == "systemInstruction" else SYSTEM_HINT
    return body


# ---------- request builders: return (url, headers, body) ----------

def req_openai(prompt, m, key):
    return ("https://api.openai.com/v1/responses",
            {"Authorization": "Bearer " + key},
            _with_hint({"model": m["openai"], "input": prompt,
                        "tools": [{"type": "web_search"}]}, "instructions"))


def req_anthropic(prompt, m, key, prior=None):
    msgs = [{"role": "user", "content": prompt}]
    if prior:
        msgs.append({"role": "assistant", "content": prior})
    return ("https://api.anthropic.com/v1/messages",
            {"x-api-key": key, "anthropic-version": str(m.get("anthropic_version", "2023-06-01"))},
            _with_hint({"model": m["anthropic"], "max_tokens": 2048,
             "messages": msgs,
             "tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": 5}]}, "system"))


def req_perplexity(prompt, m, key):
    body = _with_hint({"input": prompt}, "instructions")
    if m.get("perplexity_model"):
        body.update({"model": m["perplexity_model"], "max_output_tokens": 2048,
                     "tools": [{"type": "web_search", "search_type": "web", "max_results": 10}]})
    else:
        body["effort"] = m.get("perplexity_effort") or "low"
    return ("https://api.perplexity.ai/v1/agent", {"Authorization": "Bearer " + key}, body)


def req_gemini(prompt, m, key):
    url = ("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % m["gemini"])
    return (url, {"x-goog-api-key": key},
            _with_hint({"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                        "tools": [{"googleSearch": {}}]}, "systemInstruction"))


BUILD = {"openai": req_openai, "anthropic": req_anthropic,
         "perplexity": req_perplexity, "gemini": req_gemini}


# ---------- response parsers: raw json -> (text, citations, sources) ----------

def _dedupe(items, key=lambda x: x):
    seen, out = set(), []
    for it in items:
        k = key(it)
        if k and k not in seen:
            seen.add(k)
            out.append(it)
    return out


def parse_openai(r):
    text, cites = [], []
    for item in r.get("output", []) or []:
        if item.get("type") != "message":
            continue
        for c in item.get("content", []) or []:
            if c.get("type") == "output_text":
                text.append(c.get("text", ""))
                for a in c.get("annotations", []) or []:
                    if a.get("type") == "url_citation":
                        cites.append({"url": a.get("url"), "title": a.get("title", "")})
    cites = _dedupe(cites, key=lambda x: x["url"])
    return "\n".join(text), cites, [c["url"] for c in cites]


def parse_anthropic(r):
    text, cites, sources = [], [], []
    for b in r.get("content", []) or []:
        t = b.get("type")
        if t == "text":
            text.append(b.get("text", ""))
            for c in b.get("citations", []) or []:
                if c.get("url"):
                    cites.append({"url": c["url"], "title": c.get("title", "")})
        elif t == "web_search_tool_result":
            content = b.get("content")
            if isinstance(content, list):
                sources += [x.get("url") for x in content if x.get("url")]
    return "".join(text), _dedupe(cites, key=lambda x: x["url"]), _dedupe(sources)


def parse_perplexity(r):
    text, cites, sources = [], [], []
    for item in r.get("output", []) or []:
        t = item.get("type")
        if t == "search_results":
            sources += [x.get("url") for x in item.get("results", []) or [] if x.get("url")]
        elif t == "message":
            for c in item.get("content", []) or []:
                if c.get("type") == "output_text":
                    text.append(c.get("text", ""))
                    for a in c.get("annotations", []) or []:
                        if a.get("url"):
                            cites.append({"url": a["url"], "title": a.get("title", "")})
    cites = _dedupe(cites, key=lambda x: x["url"])
    if not cites and sources:
        # inline markers like [web:1] point into search_results; treat them as citations
        cites = [{"url": u, "title": ""} for u in sources]
    return "\n".join(text), cites, _dedupe(sources)


def parse_gemini(r):
    cands = r.get("candidates") or [{}]
    c0 = cands[0]
    text = "".join(p.get("text", "") for p in (c0.get("content", {}) or {}).get("parts", []) or [])
    gm = c0.get("groundingMetadata", {}) or {}
    cites = []
    for ch in gm.get("groundingChunks", []) or []:
        w = ch.get("web") or {}
        if w.get("uri"):
            cites.append({"url": w["uri"], "title": w.get("title", "")})
    cites = _dedupe(cites, key=lambda x: x["url"])
    return text, cites, [c["url"] for c in cites]


PARSE = {"openai": parse_openai, "anthropic": parse_anthropic,
         "perplexity": parse_perplexity, "gemini": parse_gemini}


def call(provider, prompt, models, key):
    if provider == "anthropic":
        url, h, body = req_anthropic(prompt, models, key)
        r = http_json(url, body, h)
        merged = list(r.get("content", []))
        turns = 0
        while r.get("stop_reason") == "pause_turn" and turns < 3:
            url, h, body = req_anthropic(prompt, models, key, prior=merged)
            r = http_json(url, body, h)
            merged += r.get("content", [])
            turns += 1
        r["content"] = merged
        return r
    url, h, body = BUILD[provider](prompt, models, key)
    return http_json(url, body, h)


def load_prompts(path, limit):
    if not os.path.exists(path):
        die("prompt file not found: %s (run gen_prompts.py first)" % path)
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return rows[:limit] if limit else rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None)
    ap.add_argument("--prompts", default=None, help="CSV (default config prompts.file)")
    ap.add_argument("--providers", default=None, help="comma list, default config run.providers")
    ap.add_argument("--samples", type=int, default=None)
    ap.add_argument("--limit", type=int, default=0, help="only first N prompts")
    ap.add_argument("--run-id", default=None, help="default ISO week, e.g. 2026-W46")
    ap.add_argument("--dry-run", action="store_true", help="print request shapes and cost, no calls")
    ap.add_argument("--parse-fixture", nargs=2, metavar=("PROVIDER", "FILE"),
                    help="normalise a saved raw response and print it")
    ap.add_argument("--yes", action="store_true", help="skip the cost confirmation prompt")
    a = ap.parse_args()

    if a.parse_fixture:
        prov, path = a.parse_fixture
        if prov not in PARSE:
            die("unknown provider " + prov)
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        text, cites, sources = PARSE[prov](raw)
        print(json.dumps({"provider": prov, "text": text, "citations": cites, "sources": sources}, indent=2))
        return

    cfg = load_config(a.config)
    run = cfg.get("run", {})
    global SYSTEM_HINT
    SYSTEM_HINT = run.get("system_hint") or ""
    models = cfg.get("models", {})
    providers = (a.providers.split(",") if a.providers else run.get("providers", list(BUILD)))
    for p in providers:
        if p not in BUILD:
            die("unknown provider: " + p)
    samples = a.samples or int(run.get("samples_per_prompt", 3))
    prompts = load_prompts(a.prompts or cfg.get("prompts", {}).get("file", "data/prompts.csv"), a.limit)
    n_calls = len(prompts) * len(providers) * samples
    costs = cfg.get("cost_estimate_usd_per_call", {})
    est = sum(float(costs.get(p, 0.04)) for p in providers) * len(prompts) * samples
    print("plan: %d prompts x %d providers x %d samples = %d calls, est $%.2f"
          % (len(prompts), len(providers), samples, n_calls, est), file=sys.stderr)

    if a.dry_run:
        demo = prompts[0]["prompt"] if prompts else "What is the best example product?"
        for p in providers:
            url, h, body = BUILD[p](demo, models, "DRY_RUN_KEY")
            print(json.dumps({"provider": p, "url": url, "headers": redact(h), "body": body}, indent=2))
        print("# dry run: no API calls made", file=sys.stderr)
        return

    if n_calls > int(run.get("max_calls_per_run", 800)):
        die("plan exceeds run.max_calls_per_run; lower prompts or samples")
    if est > float(run.get("budget_usd_per_run", 25)):
        die("estimated cost $%.2f exceeds run.budget_usd_per_run" % est)
    keys = {}
    for p in providers:
        k = os.environ.get(KEY_ENV[p], "").strip()
        if not k:
            die("missing %s for provider %s (or drop it with --providers)" % (KEY_ENV[p], p))
        keys[p] = k
    if not a.yes and sys.stdin.isatty():
        if input("Proceed with paid calls? type yes: ").strip().lower() != "yes":
            die("cancelled by user", 2)

    run_id = a.run_id or dt.date.today().strftime("%G-W%V")
    out_dir = cfg.get("output", {}).get("dir", "data/runs")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, run_id + ".jsonl")
    pause = float(run.get("pause_seconds", 1.5))
    errors = 0
    with open(out_path, "a", encoding="utf-8") as out:
        for pr in prompts:
            for p in providers:
                for s in range(1, samples + 1):
                    rec = {"run_id": run_id, "ts": dt.datetime.utcnow().isoformat() + "Z",
                           "provider": p, "model": models.get(p) or models.get("perplexity_model") or
                           models.get("perplexity_effort"), "prompt_id": pr["id"],
                           "intent": pr.get("intent", ""), "in_sov": pr.get("in_sov", "yes"),
                           "prompt": pr["prompt"], "sample": s, "text": "", "citations": [],
                           "sources": [], "error": None}
                    for attempt in range(3):
                        try:
                            raw = call(p, pr["prompt"], models, keys[p])
                            rec["text"], rec["citations"], rec["sources"] = PARSE[p](raw)
                            rec["error"] = None
                            break
                        except Exception as e:  # network, 429, 5xx
                            rec["error"] = str(e)[:300]
                            time.sleep(pause * (2 ** (attempt + 1)))
                    errors += 1 if rec["error"] else 0
                    out.write(json.dumps(rec) + "\n")
                    out.flush()
                    time.sleep(pause)
    print("wrote %s (%d calls, %d errors)" % (out_path, n_calls, errors))
    if errors > n_calls * 0.2:
        die("more than 20%% of calls failed; check keys and model ids", 3)


if __name__ == "__main__":
    main()
