# Keys

Set at least one. The names start with HEADCOUNT_ so the scripts never pick up a key you set for another tool. Each key goes only to the service that issued it.

| Variable | Sent to | Where to get it | Cost |
|---|---|---|---|
| `HEADCOUNT_OPENAI_API_KEY` | api.openai.com | platform.openai.com, API keys | tokens plus a search fee |
| `HEADCOUNT_ANTHROPIC_API_KEY` | api.anthropic.com | platform.claude.com, API keys (web search must be allowed) | tokens plus a search fee |
| `HEADCOUNT_PERPLEXITY_API_KEY` | api.perplexity.ai | perplexity.ai, API settings | per request |
| `HEADCOUNT_GEMINI_API_KEY` | generativelanguage.googleapis.com | aistudio.google.com, API keys | tokens plus a grounding fee |

Set keys in your shell. Never paste them into config.yaml or a chat. Then run `python3 scripts/check_setup.py`, which shows which keys are set and never prints them.

60 questions on four services, three times each, is 720 calls: roughly $15 to $25 at the planning rates in config.yaml. The script shows the estimate and stops above your budget.
