---
name: ai-visibility-tracker
description: "Tracks how often ChatGPT, Claude, Perplexity and Gemini name your brand, in what position and sentiment, and which pages they cite. Use weekly or after a launch, PR hit or content push."
---

# AI Visibility Tracker

**Outcome:** A weekly, trustworthy number for how often AI assistants recommend you versus competitors, with the pages they cite instead of you.
**Shift:** Weekly (Monday 06:00 local by default), plus on demand after a launch or content push.

## Before you start
- Run scripts with `python3` (on Windows `py -3`), from this skill's folder.
- Ask the user for their brand name, other spellings, website, category, typical buyers and up to 10 competitors. If a COMPANY.md or similar brief is in the working folder, read it first and only ask for what is missing.
- Fill `brand.*` and `competitors` in config.yaml and show the user the values before the first paid run.
- Run `python3 scripts/check_setup.py`. At least one of HEADCOUNT_OPENAI_API_KEY, HEADCOUNT_ANTHROPIC_API_KEY, HEADCOUNT_PERPLEXITY_API_KEY, HEADCOUNT_GEMINI_API_KEY must be set by the user. Drop missing providers from `run.providers`.
- Model ids change every few months. If a call returns 404 or "model not found", check the vendor's model list and update `models.*`. Do not guess.

## Workflow

### Step 1: Build or refresh the prompt set (first run, then quarterly)
1. From the user's answers, write `data/icp.json` with: category (the noun buyers type, not your internal term), 3 to 6 audiences, 3 to 6 problems, 2 to 4 use cases, 2 to 4 constraints (price, size, material), competitors (names only), brand.
2. Run `python3 scripts/gen_prompts.py --icp data/icp.json`. It writes `data/prompts.csv` with the intent mix from `prompts.mix`.
3. Edit the file by hand with these rules (see references/prompt-set-design.md):
   - Each prompt reads like a real person typing into a chat box: full sentence, one constraint, no brand name unless intent is comparison or brand_direct.
   - Remove near-duplicates (same audience and same constraint).
   - Add 5 to 10 prompts lifted from real sources: sales call notes, support tickets, Reddit thread titles, People Also Ask. Mark intent honestly.
   - Keep 40 to 80 prompts. Under 40 the share of voice swings on single answers; over 80 costs more and adds little.
4. Freeze the set. Default: no prompt changes mid-quarter, or week-over-week numbers stop being comparable. New prompts go into a "candidates" list and enter next quarter. If the user wants a change now, make it and mark the week-over-week block as not comparable.

### Step 2: Cost check and approval
1. Run `python3 scripts/run_prompts.py --dry-run`. It prints the request shape per provider and the estimated spend.
2. If estimate exceeds `run.budget_usd_per_run` (a spend default), the script stops. Ask the user: raise the budget in config.yaml, or cut prompts or providers. Keep samples at 3 or more unless the user asks otherwise.
3. First run of every new configuration: show the user the plan line ("58 prompts x 4 providers x 3 samples = 696 calls, est $20.88") and wait for yes. After that, weekly runs at or under budget run without asking.

### Step 3: Run the prompts
1. `python3 scripts/run_prompts.py --run-id <ISO week, e.g. 2026-W46> --yes`
2. Web search is switched on for every provider (OpenAI `web_search` tool, Anthropic `web_search_20250305`, Perplexity Agent API, Gemini `googleSearch` grounding). Without search, answers come from training data and miss what changed this month.
3. No system prompt by default (`run.system_hint: ""`). Any hint changes the answer.
4. If more than 20% of calls fail the script exits 3. Read the errors in the JSONL: 401 means bad key, 404 means wrong model id, 429 means raise `pause_seconds`.

### Step 4: Score
1. `python3 scripts/score.py --run data/runs/<week>.jsonl --previous data/runs/<last week>.jsonl --report-out reports/<week>.md --json-out data/scores/<week>.json --gaps-out data/gaps/<week>.json`
2. The scorer measures per provider: mention rate (with a 95% range), top-3 rate, share of voice against tracked competitors, own-site citation rate, average position, sentiment and unstable prompts. Definitions in references/metrics-and-variance.md.

### Step 5: Sanity-check the extraction (do not skip)
1. Open 10 random answers from the JSONL where the scorer said "not mentioned" and 10 where it said "mentioned". Read them.
2. If you find a false negative (brand named in a way aliases miss, for example a product line name), add the alias to config.yaml and re-run Step 4. Re-scoring is free.
3. If you find a false positive (alias is a common word), remove that alias and re-score.
4. Check sentiment on every "negative" label by reading the window. Lexicon sentiment is crude; you are the judge. Correct the count in the report text if needed and say so.

### Step 6: Decide what changed
Apply these rules to the week-over-week block:
- A move counts as real only when share of voice moved at least `scoring.significant_change_pts` AND last week's mention rate sits outside this week's 95% range. The script marks these "(real move)".
- Anything else is "inside normal variance". Say so plainly. Default: noise is not reported as a win.
- Need `scoring.min_samples_for_trend` weeks before using the word "trend".
- When one provider moves and others do not, look for a cause in that provider only: a new cited page, a model change (check the `model` field in the JSONL), a source that disappeared.
- Unstable share above 34% for a provider means the engine has not settled. These prompts are the cheapest wins; list them in the report.

### Step 7: Find why competitors win
1. From `data/gaps/<week>.json`, take the top 15 URLs cited in answers where you were absent.
2. For each, note domain type: listicle or review site, forum or Reddit thread, competitor's own page, marketplace, video, encyclopedia.
3. Gemini cites through Google redirect links; those rows are grouped by domain (`domain_only: true`). Resolve the exact page by searching the domain for the prompt topic before listing it.

### Step 8: Write the weekly report
1. Fill templates/weekly-report.md: headline number (overall share of voice and the change, with real move or noise), table by model, top 3 competitors per model, prompts won and lost with the exact prompt text, top 10 gap URLs, one paragraph on what changed and why, three next actions.
2. Write it in plain sentences. No acronyms the user has not used. Lead with the one number.

### Step 9: Log
1. Append the log entry (see Log).

## Quality gates
- At least 3 samples per prompt per provider (default). Fewer and no variance can be measured: label the report "no variance measured" at the top.
- Error rate under 20% overall and under 30% per provider. Over that, re-run the failed calls before scoring.
- Step 5 manual check completed and noted in the log ("checked 20 answers, 0 false negatives").
- Prompt set identical to last week (compare prompt ids and text). If it changed, the diff section is suppressed and the report says why.
- Every number in the report traces to the score JSON. No hand-typed figures.
- No "we are winning" or "we are losing" language without the real-move flag.

## Human checkpoints
- First paid run of any new config: show plan and cost, wait for yes.
- Any run estimated above `run.budget_usd_per_run`: the script stops; raise the budget in config.yaml when the user says so.
- Prompt set changes: user approves the new set before it is frozen.
- Reports are files. Nothing is sent or posted.
- These approvals always stay with the user.

## Outputs
- `data/prompts.csv`: frozen prompt set.
- `data/runs/<YYYY-Www>.jsonl`: raw normalised answers, one line per call.
- `data/scores/<YYYY-Www>.json`: all metrics.
- `data/gaps/<YYYY-Www>.json`: cited URLs where you were absent.
- `reports/<YYYY-Www>.md`: the weekly report.

## Log
Append a dated entry to ./logs/ai-visibility-tracker.md:
```
## 2026-11-16 (run 2026-W46)
- Ran 58 prompts x 4 providers x 3 samples, 696 calls, 4 errors, est $20.88
- Overall share of voice 17.4% (+4.2 pts, noise except Claude +8.5 real move)
- Checked 20 answers by hand: 1 missed alias added ("Ridge GTX")
- Next: work the top 15 gap pages; re-test p004 cluster next week
```
