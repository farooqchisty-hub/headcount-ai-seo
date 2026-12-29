# Headcount AI SEO

Three free SEO skills for Claude, from [Headcount AI](https://headcountai.dev).

| Skill | What you get |
|---|---|
| `ai-visibility-tracker` | How often ChatGPT, Claude, Perplexity and Gemini recommend your brand next to your competitors, and which pages they cite instead of you |
| `technical-seo-fixer` | The faults that stop your pages from ranking, in order of what they cost, with the fixes |
| `backlink-builder` | Real chances to earn a link, with a draft email for each. You send them |

## Two versions, both free

| Version | Best for | Folder |
|---|---|---|
| **headcount-ai-seo** | Most people. Instructions only: no scripts, no keys, nothing to set up | [plugins/directory](plugins/directory) |
| **headcount-ai-seo-scripts** | Larger sites and weekly numbers. Adds Python scripts that crawl a whole site and ask the AI services directly with your own keys | [plugins/full](plugins/full) |

## Install in Claude Code

```
/plugin marketplace add farooqchisty-hub/headcount-ai-seo
/plugin install headcount-ai-seo@headcount-ai
```

For the version with scripts, use `headcount-ai-seo-scripts@headcount-ai` in the second line. Install one of the two, because the skills have the same names.

Each version has its own readme that says what it runs and what it sends. Neither one sends anything to Headcount AI.

MIT licence. Questions or a bug: open an issue here.
