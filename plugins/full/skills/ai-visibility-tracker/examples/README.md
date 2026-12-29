# Worked example (EXAMPLE, FICTIONAL BRAND)

"Trailhen" is a made-up trail running shoe brand. Competitors Pinecart, Rivalry Co and Northbeam Goods are also fictional. All domains end in `.example`. The answer data is synthetic fixture data, not real model output.

## Input
- `example-input/icp.json`: what the agent wrote from your answers.
- `example-config.yaml`: config.yaml with the brand fields filled.
- `fixtures/run_week1.jsonl`, `fixtures/run_week2.jsonl`: two weeks of normalised answers (7 prompts x 4 models x 3 samples, one simulated 429 error).
- `fixtures/raw_*.json`: one raw response per provider in the vendor's real shape, used to test the parsers.

## Reproduce
```bash
cd ../scripts
python3 gen_prompts.py --config ../examples/example-config.yaml --icp ../examples/example-input/icp.json --dry-run
python3 run_prompts.py --parse-fixture openai ../examples/fixtures/raw_openai.json
python3 score.py --config ../examples/example-config.yaml \
  --run ../examples/fixtures/run_week2.jsonl --previous ../examples/fixtures/run_week1.jsonl --dry-run
```

## Output
- `example-output/prompts.csv`: generated prompt set (59 prompts).
- `example-output/report-2026-W46.md`: weekly report.
- `example-output/score-2026-W46.json`: full metrics.
- `example-output/gaps-2026-W46.json`: list of pages to work on.

Reading the example: Claude's share of voice rose 8.5 points and last week's mention rate sits outside this week's range, so it is flagged a real move. The other models moved inside normal variance and the report says so.
