# APIs used (checked Nov 2026)

## Search Console Search Analytics
- `POST https://www.googleapis.com/webmasters/v3/sites/{siteUrl}/searchAnalytics/query`
- Body: `startDate`, `endDate` (YYYY-MM-DD), `dimensions` (page, query, country, device, date, searchAppearance), `rowLimit` up to 25,000, `startRow` for paging, `type` (web, image, video, news, discover, googleNews), `dataState` (final or all).
- Data lags about 2 to 3 days. Anonymised queries are dropped from query-level rows, so page totals exceed the sum of query rows.
- The Generative AI report (AI Overviews and AI Mode impressions) is in the UI only as of Nov 2026.

## URL Inspection
- `POST https://searchconsole.googleapis.com/v1/urlInspection/index:inspect`, body `inspectionUrl`, `siteUrl`, `languageCode`.
- Returns `inspectionResult.indexStatusResult`: `verdict` (PASS, NEUTRAL, FAIL), `coverageState`, `robotsTxtState`, `indexingState`, `pageFetchState`, `lastCrawlTime`, `googleCanonical`, `userCanonical`.
- Quota about 2,000 per day and 600 per minute per property. It reads Google's index; it does not request indexing.

## CrUX API
- `POST https://chromeuxreport.googleapis.com/v1/records:queryRecord?key=KEY`, body with `origin` or `url`, optional `formFactor` (PHONE, DESKTOP, TABLET), `metrics`.
- p75 at `record.metrics.<metric>.percentiles.p75`. 404 means not enough data. 28-day rolling window, updated daily.

## PageSpeed Insights v5
- `GET https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url=...&strategy=mobile&category=performance&key=KEY`
- Field data in `loadingExperience.metrics` (CLS percentile is x100). Lab score at `lighthouseResult.categories.performance.score` (0 to 1). Opportunities at `lighthouseResult.audits.*.details.overallSavingsMs`.
- Each call runs a Lighthouse test; allow 30 to 60 seconds.

## Sources
- developers.google.com/webmaster-tools/v1/searchanalytics/query
- developers.google.com/webmaster-tools/v1/urlInspection.index/inspect
- developer.chrome.com/docs/crux/api
- developers.google.com/speed/docs/insights/v5/get-started
