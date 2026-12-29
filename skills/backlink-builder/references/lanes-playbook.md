# Link lanes playbook

What practitioners report working in 2025 and 2026: digital PR built on original data and expert commentary is rated the most effective tactic in industry surveys (Editorial.Link 2025 survey: 48.6% of SEOs named digital PR first; BuzzStream reports data-led content and expert commentary as the top digital PR tactics). Cheap, high-conversion tactics (unlinked mentions, image attribution) and steady, lower-conversion ones (broken links, guest posts) fill the rest. Links still matter in AI search: AI answers lean on the same well-cited sources.

## Lane 1: Journalist and expert requests (reactive PR)
- Effort: low per pitch, daily habit. Speed and specificity win.
- Target: 3 to 10 answers a week per expert; 1 to 4 placements a month is a strong start.
- Also reactive: when a news story breaks in your niche, pitch a data point or a comment to journalists who covered the previous story, same day.

## Lane 2: Unlinked mentions to links
- Find: brand, product, founder and expert names, plus your stats quoted without credit.
- Ask: add a link to the specific page that supports what they wrote. Thank, do not demand.
- Expect: the highest conversion of any outreach lane, because they already chose you.
- Variant: image and chart reclamation. Reverse image search your charts, photos and infographics; ask for a credit link.

## Lane 3: Broken links and resource pages
- Find resource pages, guides and "useful tools" lists. Check outbound links (`check_links.py broken`).
- Only pitch when your page is a true replacement (check the dead page in the Wayback Machine).
- Multiply: one dead resource is often linked from dozens of pages; pitch all of them.
- Expect: low single-digit success per email in published tests (Ahrefs reported about 4% in one test), so prospect volume and fit matter.

## Lane 4: Link-bait assets
Asset types ranked by how often they earn links in B2B and ecommerce:
1. Free tools and calculators that solve a recurring job (tip pool calculator, shipping cost calculator).
2. Original data studies from first-party data ("we analysed 40,000 restaurant shifts").
3. Statistics pages for queries writers search when they need a number ("restaurant labor cost statistics 2027"). Writers find the page and cite it, with no outreach (the "reverse outreach" approach described by Backlinko).
4. Annual reports and indexes (repeatable each year, links compound).
5. Templates and checklists.
Selection rule: build only if the asset's target query has real demand, there are at least 20 pages linking to similar assets, and you can make something clearly better or more current.
Promotion list: pages linking to outdated or weaker versions, writers who covered the topic in 12 months, newsletters, and communities where sharing is allowed.

## Lane 5: Guest posts and podcast guesting
- Guest posts: editorial sites with named authors and real readers only. Topic ideas built on the expert's data. Bio link or a natural in-body link that helps the reader. Natural anchors and unpaid posts only.
- Podcasts: shows with recent guest episodes and an ICP audience. Pitch 3 angles. Show notes links and the audience are the value.
- Cap: `max_guest_pitches_per_week` (default 5). This lane is slow; keep it a steady trickle.

## Lane 6: Competitor backlink gap
- Domains linking to 2+ competitors but not you (`gap_analysis.py`).
- Find why they linked: reviews, roundups, integrations, quotes, tools lists. Route each to the right lane.
- Data: DataForSEO Backlinks (pay per call), Ahrefs API v3 (enterprise plans), or free: Search Console for your own links, Ahrefs and similar free checkers for the top 100 of a competitor.

## Lane economics (to choose where to spend time)
Track links won per 10 pitches and per hour, by lane, over 8 weeks. Typical ordering: mentions and image credits highest conversion, journalist requests next (with strong experts), then resource and broken link, then guest posts. Link-bait assets have the highest ceiling but need build time.

## Sources
- Editorial.Link, link building survey 2025 (518 SEO professionals), editorial.link.
- BuzzStream, "70 Link Building Statistics" and "Is Link Building Dead? (15 Data Studies)", buzzstream.com/blog.
- Search Engine Land, "AI search: links still matter, SEO survey", searchengineland.com.
- Backlinko, "Reverse Outreach" case study, backlinko.com/reverse-outreach.
- Ahrefs blog, broken link building test and "Link builders share strategies that work", ahrefs.com/blog.
- ClickIntelligence, definitive link building guide (image link building), clickintelligence.co.uk.
- Note: methods synthesised from practitioner guides and surveys; individual X/Twitter threads were not retrieved for this build.
