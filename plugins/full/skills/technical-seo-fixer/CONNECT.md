# Keys

The crawler needs no key. Both keys below are free and optional. The names start with HEADCOUNT_ so the scripts never pick up a key you set for another tool.

| Variable | Sent to | Where to get it | Used for |
|---|---|---|---|
| `HEADCOUNT_GSC_ACCESS_TOKEN` | Google Search Console API | An OAuth token with the read-only scope `https://www.googleapis.com/auth/webmasters.readonly` | clicks at stake, index status |
| `HEADCOUNT_GOOGLE_API_KEY` | Chrome UX Report and PageSpeed Insights APIs | Google Cloud console, Credentials; limit the key to those two APIs | Core Web Vitals |

Without them the audit still runs, and the report says that traffic was not used to set priorities.
