---
name: backlink-builder
description: "Earns backlinks: journalist requests, unlinked mentions, broken link and resource outreach, guest posts and podcasts, tracked to live links."
---

# Backlink Builder

**Outcome:** Real, earned links from relevant sites with real readers, every week, tracked from first pitch to live link. Earned links only: no paid links, no link exchanges.
**Shift:** Daily at 07:30 and 13:30 local (journalist requests move in hours). Weekly on Monday: mentions, broken links, gap and guest/podcast prospecting, follow-ups, live-link check. Monthly: one link-bait asset planned or promoted.

## Before you start
- Run scripts with `python3` (on Windows `py -3`), from this skill's folder.
- Ask the user for their site, topics, competitors, and the people who can be quoted. If a COMPANY.md or similar brief is in the working folder, read it first and only ask for what is missing.
- Build `./data/links/experts.json`: each spokesperson with name, title, credentials, topics, topics to avoid, a 2-line bio, headshot URL, and 5 facts or numbers they can share. Use only facts the user gave you.
- Load `config.yaml`, the tracker `./data/links/tracker.csv` (from `templates/tracker.csv`) and the do-not-contact list. Do not email anyone twice in the same lane within `recontact_days` (90) unless they replied.
- Nothing needs a paid key. DataForSEO or Ahrefs data is optional.

## Workflow

### Step 1: Journalist and expert requests (daily, highest priority)
Collect today's requests from the sources the user has joined (see `references/journalist-platforms.md`): Qwoted, Featured (and its HARO newsletter), Source of Sources, MentionMatch (formerly Help a B2B Writer), SourceBottle, plus #journorequest and #prrequest on X and Bluesky (search the hashtags, last 12 hours). Email digests arrive in the user's inbox: read them via the mail MCP (read only) or have the user forward them to a folder. Parse each into the request JSON shape (`examples/fixtures/requests.json`).
Run `python3 scripts/triage_requests.py ./data/links/requests-YYYY-MM-DD.json`. Act on `answer_now` within 2 hours of the request and `answer_today` before the deadline; `maybe` only if under `daily_pitch_cap`. Paid placements ("contribution fee", "sponsored roundup") are skipped.

### Step 2: Draft expert answers
For each request, draft with `templates/expert-answer.md`:
- First sentence answers the question directly, quotable on its own.
- One proprietary number or specific example from experts.json. No generic advice anyone could give.
- Stay under the word limit (default 150 words). No links in the body unless the platform asks; put the site in the bio line.
- Credentials and a 2-line bio, headshot link, the expert's real name. Quotes and credentials come from experts.json, and the named expert reviews every draft before it goes.
Show drafts to the user (checkpoint). The user submits approved answers on the platform.

### Step 3: Unlinked brand mentions (weekly)
Find pages that mention the brand, product or expert names without linking: web search for `"Brand" -site:yourdomain.com` (last 30 days), Google Alerts digest in the mail inbox, DataForSEO Content Analysis or Ahrefs if available, and the `check_links.py verify` output (placements that quoted us but dropped the link). Verify each with `check_links.py verify`. Score with `score_prospects.py` (lane `mention`). Draft the reclaim email (`templates/outreach-emails.md`, "mention"): thank them, point to the exact sentence, suggest the most useful URL (the page that backs the claim, not always the homepage). Unlinked mention reclaims convert far better than cold outreach because the writer already chose to cite you.

### Step 4: Broken links and resource pages (weekly)
Find resource pages and guides in the niche: searches like `"<topic>" inurl:resources`, `"<topic>" "useful links"`, `intitle:"<topic> guide"`. For each candidate run `python3 scripts/check_links.py broken --url <page>`. A dead link is a prospect only when we have (or will build) a page that genuinely replaces what the dead link pointed to: check the dead URL in the Wayback Machine (web.archive.org/web/*/<url>) to see what it was. Score with lane `broken`. Draft the "broken" email: specific dead link, its anchor, and our replacement. Expect a low hit rate (single digit percent in published tests); volume comes from finding one dead resource linked by many pages: check who else links to the dead URL (backlink API or the free Ahrefs broken link checker) and pitch them all.

### Step 5: Link-bait assets and promotion (monthly)
Pick one asset per month from `references/lanes-playbook.md` "asset types": a free calculator or tool, a data study from first-party data, a statistics page for a query journalists search ("<topic> statistics 2027"), an annual report, or a template. Choose by: search demand for the asset's query, how many existing pages link to similar assets (backlink API or manual count), and whether we own unique data. Write the brief (`templates/asset-brief.md`), hand the build to the user or their developer, then build a promotion list: every page that links to a competing or outdated version of the asset, writers who covered the topic in the last 12 months, and newsletters in the niche. Pitch it as a resource, not as a favour. Also watch for others using our charts or images without credit (reverse image search) and ask for attribution links.

### Step 6: Guest posts and podcasts (weekly, capped)
Guest posts: only sites that pass prospect scoring and publish editorial content by named authors. Skip sites that sell posts. Pitch 3 specific topic ideas tied to the expert's data. Default anchor: the author bio or a natural phrase where it helps the reader (Google lists keyword-anchored guest posts as link spam). Podcasts: find shows the ICP listens to (Apple Podcasts and Spotify search, "<topic> podcast" plus guest pages), check they had a guest episode in the last 60 days, pitch the expert with 3 episode angles. Show notes usually link the guest's site.

### Step 7: Competitor backlink gap (monthly)
Export referring domains for the user's site and 3 to 5 competitors: DataForSEO Backlinks API (`backlinks/referring_domains/live`, paid per call, capped by `dataforseo_max_spend_usd`), Ahrefs API v3 (`refdomains`), or free sources (Search Console "Top linking sites" for your own site, Ahrefs free backlink checker top 100 for competitors, manual). Run `python3 scripts/gap_analysis.py --ours ours.csv --competitor a.csv ...`. Domains linking to 2+ competitors are warm: open the linking page, find why they linked (review, roundup, integration, quote), and route each to the matching lane (roundup = ask for inclusion with evidence, quote = journalist lane, integration = partner page). Leave bought placements out.

### Step 8: Score every prospect
All lanes go through `python3 scripts/score_prospects.py prospects.csv --topics "<the user's topics>"`. Pursue 55+. Default: drop prospects with `reject_link_farm_flags` (2) or more link-farm flags, review if 1. Real traffic matters more than DR: a DR 30 site with 20,000 real monthly visitors in the niche beats a DR 70 site with no readers. Find the right person (author byline, editor page, site contact page, or an email finder the user has connected) and record the source of every email address.

### Step 9: Outreach, follow-ups and tracking
Drafts per lane from `templates/outreach-emails.md`: under 120 words, one ask, personalised first line that proves you read the page, plain text, no tracking pixels. Save drafts only. The user sends them. Follow-up rule: one follow-up after 5 business days, a final one after 10 only for journalist and mention lanes; then stop and mark `closed_no_reply`. Opt-outs go to the do-not-contact list.
Every pitch is a row in `tracker.csv` (lane, prospect, score, contact, sent date, follow-ups, status, live URL, rel, anchor, first seen). Weekly run `python3 scripts/check_links.py verify --tracker ./data/links/tracker.csv`; mark `live`, `nofollow`, `removed`. A placement that quoted us without a link goes back into Step 3.

### Step 10: Report and learn
Weekly summary: pitches sent per lane, reply rate, links won, link rel mix, referring domains gained (Search Console Links report, free), and which lanes produce links per hour of work. Shift effort toward the lanes with the best links per pitch over the last 8 weeks.

## Quality gates
- Earned links only. No paid links, link exchanges, private blog networks or link inserts. See `references/link-quality-and-spam-policy.md`.
- Every prospect scored. Default: prospects with 2+ link-farm flags are not contacted.
- Every expert answer contains a specific fact the expert can stand behind, within the word limit, and is reviewed by the named expert (default).
- Default outreach: under 120 words, one ask, no fake compliment, names and page details real and checked.
- Default anchors: the brand name, the page title, or a natural phrase. No exact-match commercial anchors.
- Do-not-contact and 90-day defaults applied.

## Human checkpoints
- Every journalist answer before submission (the named expert approves).
- Every outreach email before sending (drafts are saved, not sent).
- Any guest post draft before submission.
- Any spend: link-bait asset production costs, paid data (DataForSEO, Ahrefs) above the configured cap.
- These approvals always stay with the user.

## Outputs
- `./data/links/requests-YYYY-MM-DD.json`, `./data/links/answers-YYYY-MM-DD.md`, `./data/links/prospects-YYYY-MM-DD.csv`, `./data/links/tracker.csv`, `./data/links/assets/<asset>.md`, `./data/links/report-YYYY-MM-DD.md`.

## Log
Append to `./logs/backlink-builder.md`: requests triaged and answered, emails drafted and sent per lane, replies, links won (url, rel, DR, traffic), links lost, paid API spend, next actions.
