# Metrics and variance

AI answers are random draws. The same prompt sent twice can name different brands. Every number here is built to survive that.

## The metrics (per model, unbranded prompts only)
| Metric | Formula | Use it for |
|---|---|---|
| Mention rate | answers naming you / answers | Headline reach |
| 95% range | Wilson interval on mention rate | Deciding if a change is real |
| Top-3 rate | answers with you among first 3 tracked names / answers | Being recommended, not just listed |
| Share of voice | your mentions / all tracked-brand mentions (each brand once per answer) | Position against named competitors |
| Own-site citation rate | answers citing your domain / answers | Whether engines trust your pages as a source |
| Average position | mean rank among tracked names when mentioned | Order inside list answers |
| Unstable prompts | prompt x model cells where you appear in some samples but not all | Where the engine has not settled; cheapest to move |
| Brand sentiment | positive, neutral, negative on brand_direct prompts and around mentions | Reputation risk |

Position uses order of first appearance among tracked names. It does not count untracked brands, so add every competitor that appears often.

## Is the change real?
A change is called real only when both are true:
1. Share of voice moved at least 8 points (config `scoring.significant_change_pts`).
2. Last week's mention rate is outside this week's 95% range.

Rough guide to the 95% range half-width at a 50% mention rate:
| Answers per model | Half-width |
|---|---|
| 60 (20 prompts x 3) | about 12 pts |
| 120 (40 x 3) | about 9 pts |
| 180 (60 x 3) | about 7 pts |
| 240 (80 x 3) | about 6 pts |

Two weeks of moves in the same direction inside the range is still noise. Three weeks is a candidate trend; check for a cause.

## Causes to check when a model moves
1. Model changed: compare the `model` field in this week's JSONL with last week's.
2. A new page entered the citations (diff the gaps file).
3. A cited page dropped you (a listicle update).
4. Search provider change: engines switch or blend search backends without notice.
5. Your own site blocked a search crawler (check robots.txt and server logs).

## What these numbers are not
- Not the consumer app. API defaults, location and personalisation differ. It is a fixed panel you can compare week to week.
- Not traffic. Google's Search Console added a generative AI report in 2026 with impressions only (AI Overviews and AI Mode combined, no clicks, no prompts, not in the API as of Nov 2026). Use it as a separate signal for Google surfaces.

## Sources
- Wilson score interval: E. B. Wilson, JASA 1927; standard for small-sample proportions.
- Anthropic web search tool docs (platform.claude.com/docs/en/agents-and-tools/tool-use/web-search-tool).
- OpenAI web search guide (developers.openai.com/api/docs/guides/tools-web-search).
- Search Engine Journal, Search Console AI reports rollout, 2026 (searchenginejournal.com/google-search-console-ai-reports-rolled-out-worldwide/587836).
- Fivetran community thread on the generative AI report not being exposed in the Search Analytics API, 2026.
