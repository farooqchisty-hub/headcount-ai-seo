# Link quality and Google's spam policy

This is why the skill earns links and never buys or swaps them.

## What Google counts as link spam
Google's spam policies define link spam as links intended to manipulate rankings. Examples Google lists:
- Buying or selling links for ranking purposes: money, goods or services in exchange for links, including sending a free product in return for a post with a link.
- Excessive link exchanges ("link to me and I will link to you") and partner pages made only for cross-linking.
- Automated programs or services that create links.
- Requiring a link as part of a contract or terms without letting the owner qualify it.
- Text ads or links that pass ranking credit.
- Advertorials, native ads, guest posts or press releases that pass ranking credit or use optimized (keyword-rich) anchor text.
- Low-quality directory or bookmark site links, widely distributed footer or template links, forum signature links, keyword-rich widget links.
- Low-value content created mainly to manipulate linking signals.
Private blog networks (PBNs, networks of sites, often on expired domains, that exist to link out) fall under this definition. Google's SpamBrain system detects and neutralises many of these links, and manual actions can remove a site from results. Even when a penalty does not land, the money is wasted because the links are ignored.
Labelled paid placements (`rel="sponsored"` or `nofollow`) carry no penalty risk; they work as advertising.

Related risk: site reputation abuse. Publishing your content on a strong third-party site mainly to exploit its ranking signals (for example, paying for "coupon" or "best X" pages on a news site) is a separate spam policy.

## Prospect quality checklist (encoded in score_prospects.py)
Pursue when:
- The page is about your topic (relevance carries the most weight).
- The site has real organic traffic (rule of thumb: at least 1,000 monthly visits, stable or growing).
- Named authors, editorial standards, a real about and contact page.
Reject when 2 or more of these are true:
- High DR but almost no organic traffic.
- Traffic down more than 60% in 6 months.
- More than 100 outbound domains on a normal article.
- A "write for us" page plus many sponsored posts (sells links).
- Casino, loans, pills or adult anchors in outbound links.
- Referring domains far exceed the audience.

## Anchor text
Default: ask for the brand name, the page title, or a natural phrase. Exact-match commercial anchors on guest posts and press releases are named link spam, so do not ask for them.

## Offers in outreach
Outreach offers value (data, a better resource, a quote), never money, products or a reciprocal link. Reviewers who get a gifted product often add `rel="sponsored"`.

## Sources
- Google Search Central, "Spam policies for Google web search", developers.google.com/search/docs/essentials/spam-policies.
- Google Search Central, "Qualify your outbound links to Google" (rel sponsored, nofollow, ugc), developers.google.com/search/docs/crawling-indexing/qualify-outbound-links.
- Google, spam update announcements 2024 to 2025 (site reputation abuse, SpamBrain), status.search.google.com.
- Practical Ecommerce, "Google's spam updates explained".
