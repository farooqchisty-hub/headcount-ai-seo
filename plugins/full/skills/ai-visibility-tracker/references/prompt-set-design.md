# Prompt set design

The prompt set is the measuring instrument. A bad set gives a precise number for the wrong question.

## Principles
1. **Buyer language, not brand language.** Write the noun the buyer types ("trail running shoe"), not your category label ("performance footwear system"). Pull wording from support tickets, sales notes, Reddit thread titles, People Also Ask and review text.
2. **Full sentences with one constraint.** Chat prompts are longer than search queries. "Best trail shoe for flat feet under $140" behaves differently from "best trail shoe". One constraint per prompt keeps answers comparable.
3. **Intent mix.** Default mix (config `prompts.mix`):
   | Intent | Share | Why |
   |---|---|---|
   | category_best | 30% | The money prompts. Most purchase research starts here. |
   | problem_solution | 25% | Buyers who do not know the category yet. Earliest wins. |
   | comparison | 20% | Late stage. Competitor names in the prompt; you must appear as the alternative. |
   | use_case | 15% | Niche situations where small brands beat leaders. |
   | brand_direct | 10% | "Is X any good". Measures sentiment, excluded from share of voice. |
4. **Unbranded share of voice only.** Prompts that name you inflate share of voice. They are scored separately as brand sentiment.
5. **Size: 40 to 80.** With 3 samples per prompt per model, 60 prompts gives 180 answers per model. The 95% range on a 50% mention rate is then about plus or minus 7 points. At 20 prompts it is plus or minus 13 points, too wide to see most changes.
6. **Freeze per quarter.** Changing prompts breaks the week-over-week line. Collect candidates; swap at quarter start and note the break in the report.

## Sources for real prompts
- Support inbox: the first line of pre-purchase questions.
- Sales call notes: "we were comparing you with..."
- Reddit and forums: thread titles in your category subreddits.
- Google People Also Ask and autocomplete for the category noun.
- Your own site search log.

## Anti-patterns
- Prompts that only you would answer well ("best shoe with RidgeLock technology").
- Prompts with two constraints that no product meets.
- Copies of the same prompt with a different audience word, all landing in one intent bucket.
- Asking the model to "list brands in order": it changes the answer shape users see.

## Sources
- Aggarwal et al., "GEO: Generative Engine Optimization", KDD 2024 (arxiv.org/abs/2311.09735): prompt-level visibility measurement method.
- Peec AI, "Top domains cited by AI search", analysis of 30M sources, 2026 (peec.ai/blog).
- Search Engine Journal, "State of AI search optimization 2026" (searchenginejournal.com/state-of-ai-search-optimization-2026/564367/).
- elmohq/elmo (MIT) prompt tracking model, github.com/elmohq/elmo.
