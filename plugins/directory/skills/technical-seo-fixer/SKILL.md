---
name: technical-seo-fixer
description: "Finds the technical faults that stop pages from ranking, such as broken links, noindex tags, wrong canonicals and missing sitemap pages, sorts them by what they cost, and writes the fixes. Use when the user asks for a technical SEO check or after a drop in search traffic."
---

# Technical SEO Fixer

**Outcome:** the faults that block ranking, in order of what they cost, each with an exact fix and a way to check it.

## Step 1: Agree on the scope
Ask for the site address, the platform (Shopify, WordPress, Webflow or custom), and whether anything changed lately, such as a new theme or a move. Ask for a Search Console export of pages with clicks and impressions if they have one. Without it, say in the report that traffic was not used to set the order.

## Step 2: Choose the pages
Read robots.txt and the sitemap. Pick up to 30 pages: the home page, the main pages for each template (category, product, article), the pages with the most clicks, and a few from deep in the sitemap. Do not open pages that robots.txt disallows. If the site blocks the requests, tell the user and stop. Do not try to get around it.

## Step 3: Check each page
For each page note:
- Status and redirects. A page in the sitemap should load directly.
- Title, description and main heading: present, one of each, different from other pages.
- The robots meta tag and the canonical link: does either one tell search engines to skip a page that should rank?
- Internal links: broken ones, ones that go through a redirect, and pages that nothing links to.
- Whether the main text is in the page source, or appears only after scripts run.
- Images without alt text, and structured data that does not match the page.

Some fetch tools return only the visible text. When you cannot see the page source, say so, and ask the user to paste it for one page per template. Never report a tag as missing if you could not look for it.

## Step 4: Set the order
Use [the priority guide](references/priorities.md). A page that earns clicks and is broken or hidden from search comes first. Wording and length issues come last.

## Step 5: Find the cause
Group faults that share a cause. Twenty duplicate titles are usually one template setting, so write one ticket and not twenty. Remove anything that is meant to be that way, such as noindex on cart, account and search pages.

## Step 6: Write the fixes
One ticket per cause: the problem in one sentence, the pages affected, the cause, the exact change with the menu path or the line to edit, how to check it worked, and the clicks at stake if known.

If the user has connected the site's code, offer to make the change on a branch. Ask before opening a pull request, and never change the live site directly. A person should review every change to robots.txt, redirects and canonicals.

## Step 7: Check again
After the fix is live, open the affected pages again and confirm the fault is gone. Search engines can take two to four weeks to update, so say that when the user asks why nothing has moved.
