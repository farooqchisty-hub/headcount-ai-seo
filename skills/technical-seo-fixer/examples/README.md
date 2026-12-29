# Worked example (EXAMPLE, FICTIONAL BRAND)

"Trailhen" is a fictional trail shoe store. The site in `fixtures/site/` is a tiny static site built to contain common faults. It was served locally with `python3 -m http.server 8765` and crawled for real; URLs in the outputs were rewritten from 127.0.0.1 to trailhen.example for readability. GSC, CrUX and PageSpeed data are fixture files in the vendors' real response shapes.

## Faults planted
- A product page linked from the home page that does not exist (404, 2 links).
- A discontinued product in the sitemap returning 404 while still getting 35 clicks.
- A product variant whose canonical points at the main product but which sits in the sitemap.
- A blog post in the sitemap set to noindex.
- An orphan landing page Google crawled but did not index.
- A link through a redirect, a short title, a long title, two H1s, an image without alt, a duplicate meta description.

## Reproduce
```bash
cd fixtures/site && python3 -m http.server 8765 --bind 127.0.0.1 &
cd ../../../scripts
python3 crawl.py --start http://127.0.0.1:8765/ --sitemap http://127.0.0.1:8765/sitemap.xml --delay 0 --out /tmp/crawl
python3 psi_crux.py --parse-fixture psi ../examples/fixtures/raw_psi.json
python3 gsc.py inspect --parse-fixture ../examples/fixtures/raw_inspect.json
python3 prioritize.py --issues /tmp/crawl/issues.json --dry-run
```
(Fixture traffic files use trailhen.example URLs. On a fresh local crawl, replace them with http://127.0.0.1:8765 URLs before running prioritize with --gsc.)

## Output
- `example-output/crawl/`: pages.csv, links.csv, issues.json
- `example-output/tickets.md`: 15 tickets, P0=3, P1=4, P2=5, P3=3
- `example-output/tickets.csv`: one row per URL and issue
