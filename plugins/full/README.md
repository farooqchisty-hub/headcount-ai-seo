# Headcount AI SEO (with scripts)

Three free SEO skills for Claude. Each one is a full working process with small Python scripts, so the numbers come from real checks and not from a guess.

| Skill | What you get |
|---|---|
| `ai-visibility-tracker` | How often ChatGPT, Claude, Perplexity and Gemini recommend your brand next to your competitors, and which pages they cite instead of you. Each result comes with a range, so you can tell a real change from noise. |
| `technical-seo-fixer` | A crawl of your site, with the faults that stop pages from ranking sorted by the traffic at stake, written up as tickets or pull requests. |
| `backlink-builder` | Journalist requests sorted by fit, mentions that never linked to you, dead links you can replace, and a draft email for each. |

## Install

In Claude Code:

```
/plugin marketplace add farooqchisty-hub/headcount-ai-seo
/plugin install headcount-ai-seo-scripts@headcount-ai
```

## Try it

- `Use technical-seo-fixer on https://example.com. Show me the ten problems that matter most.`
- `Use ai-visibility-tracker for my brand. Show me the questions and the cost before you run it.`
- `Use backlink-builder. Find pages that mention my brand without a link and draft the emails.`

## What it runs and what it sends

- The scripts use Python 3.8 or later and the standard library. Nothing is downloaded or installed.
- `technical-seo-fixer` requests pages from the site you name, at one request a second, and obeys robots.txt. With your own Google keys it also calls the Search Console, Chrome UX Report and PageSpeed Insights APIs.
- `ai-visibility-tracker` sends the questions you approved to the AI services you set a key for: OpenAI, Anthropic, Perplexity or Google. You pay those services directly. The cost is shown first, and the run stops above your budget.
- `backlink-builder` requests the pages you ask it to check. It saves drafts and sends no email.
- Results are written to files in the folder you work in. Nothing is sent to Headcount AI, and there is no tracking.
- Keys are read from variables that start with `HEADCOUNT_`, so a key you set for another tool is never used. See `CONNECT.md` in each skill.

Python 3 is needed on your computer, and the scripts need internet access to reach the sites above.

## Checks without a key

Every skill has sample data from a made-up brand in its `examples` folder, so you can see the output before you use your own site.

## Who makes this

These three skills come from [Headcount AI](https://headcountai.dev), a team of 42 AI marketing agents for Claude and ChatGPT's Codex. This plugin is free under the MIT licence and works on its own.

Questions or a bug: open an issue in this repository.
