# Example output (example, fictional brand: Tidewater Payroll)

## Journalist triage (scripts/triage_requests.py)
| Request | Action | Score | Expert | Hours left |
|---|---|---|---|---|
| Q-881 Brightline Business Weekly, rising labor costs | answer_now | 96 | Maya Chen | 12 |
| J-77 #journorequest tip pooling (Metro Daily Food) | answer_now | 94.5 | Maya Chen | 7 |
| F-2210 Ledger Lane, payroll tax mistakes | answer_today | 83 | Luis Ortega, CPA | 57 |
| M-3 SaaS Operators Blog, first hire | answer_today | 80.5 | Maya Chen | 39 |
| S-19 "sponsored roundup, contribution fee" | skip | 0 | | paid placement |
| Q-902 nurses, shift differentials | skip | 0 | | requires RN |

Draft for Q-881 (148 words, Maya to review): "Restaurants that survive wage increases price the shift, not the menu. In anonymised data from 1,900 restaurants on our platform, labor cost per cover rose 11% on Friday nights after the last state increase, but only 3% on weekday lunches..."

## Prospects (scripts/score_prospects.py)
| Domain | Lane | Score | Status |
|---|---|---|---|
| foodbizinsider.example | broken | 91.4 | pursue |
| restaurantownerdaily.example | mention | 91.0 | pursue (mentions us, no link) |
| kitchenledger.example | resource | 81.7 | pursue |
| hospitalityhq.example | podcast | 80.6 | pursue |
| smallbiztools.example | gap | 63.2 | reject: traffic collapsed, sells guest posts |
| bestbizlinks.example | guest | 53.0 | reject: 6 link-farm flags |

## Broken links (check_links.py broken, kitchenledger resources page)
2 dead outbound links: "Tip pooling calculator" (404) and "Hiring checklist" (DNS failure). We have a live tip pool calculator, so the first is a pitch; the hiring checklist becomes an asset idea.

## Live link check (check_links.py verify)
- brightline.example: live, follow, anchor "Tidewater Payroll".
- ledgerlane.example: quoted Luis but no link: moved to the unlinked mention lane, reclaim email drafted.
- kitchenledger.example: live, follow.

## Gap (gap_analysis.py)
foodbizinsider.example links to all 3 competitors (tools roundup), restaurantownerdaily.example and hospitalityhq.example to 2. pbn-farm.example (DR 48, zero traffic) and seo-stats-site.example filtered out.

## This week
Drafted: 4 expert answers, 1 mention reclaim, 1 broken link pitch, 1 resource pitch, 1 podcast pitch. Sent: 0 (waiting for approval). Paid API spend: $0 (dry run).
