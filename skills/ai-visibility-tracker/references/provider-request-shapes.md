# Provider request shapes (checked Nov 2026)

Vendors change these. When a call fails with 400 or 404, re-read the vendor page before editing code.

## OpenAI: Responses API
- `POST https://api.openai.com/v1/responses`, header `Authorization: Bearer $HEADCOUNT_OPENAI_API_KEY`
- Body: `{"model": "<id>", "input": "<prompt>", "tools": [{"type": "web_search"}]}`. Optional `search_context_size` on the tool: low, medium (default), high.
- Answer: `output[]` item with `type: "message"`, `content[]` with `type: "output_text"` and `text`.
- Citations: `annotations[]` with `type: "url_citation"`, `url`, `title`, `start_index`, `end_index`.
- The `output` array also holds `web_search_call` items with the query used.

## Anthropic: Messages API with web search tool
- `POST https://api.anthropic.com/v1/messages`, headers `x-api-key`, `anthropic-version` (stable value `2023-06-01`), `content-type: application/json`.
- Tool: `{"type": "web_search_20250305", "name": "web_search", "max_uses": 5}`. Newer versions `web_search_20260209` and `web_search_20260318` add dynamic filtering via code execution; the basic version is used for comparable answers.
- Answer: `content[]` blocks with `type: "text"`. Cited text blocks carry `citations[]` of `type: "web_search_result_location"` with `url`, `title`, `cited_text`.
- Sources: `web_search_tool_result.content[]` of `web_search_result` with `url`, `title`, `page_age`.
- `stop_reason: "pause_turn"` means send the assistant content back to continue. The script does this up to 3 times.
- Errors come back as 200 with `web_search_tool_result_error` and an `error_code` (too_many_requests, max_uses_exceeded, unavailable).
- Price: $10 per 1,000 searches plus tokens.

## Perplexity: Agent API
- `POST https://api.perplexity.ai/v1/agent` (alias `/v1/responses`), header `Authorization: Bearer $HEADCOUNT_PERPLEXITY_API_KEY`.
- Body: `{"input": "<prompt>", "effort": "low"}` for a preset, or `{"model": "provider/model", "tools": [{"type": "web_search"}], "max_output_tokens": 2048}`. Anthropic models on Perplexity require `max_output_tokens`.
- Output: `search_results` item with `results[]` (`url`, `title`, `snippet`, `date`) and a `message` item with `output_text` and `annotations[]`. Some responses carry inline markers like `[web:1]` with empty annotations; the script then treats search results as citations.
- Sonar chat completions support ended 27 Sep 2026.

## Gemini: generateContent with Google Search grounding
- `POST https://generativelanguage.googleapis.com/v1beta/models/<model>:generateContent`, header `x-goog-api-key`.
- Body: `{"contents": [{"role": "user", "parts": [{"text": "<prompt>"}]}], "tools": [{"googleSearch": {}}]}`.
- Answer: `candidates[0].content.parts[].text`.
- Citations: `candidates[0].groundingMetadata.groundingChunks[].web.uri` and `.title`; `webSearchQueries[]`; `groundingSupports[]` maps text segments to chunks.
- `uri` is usually a `vertexaisearch.cloud.google.com/grounding-api-redirect/...` link. `title` holds the source domain. The scorer groups these by domain.
- Google also offers a newer Interactions API (`POST /v1beta/interactions` with `tools: [{"type": "google_search"}]`, `url_citation` annotations). generateContent remains listed and is used here.

## Sources
- developers.openai.com/api/docs/guides/tools-web-search
- platform.claude.com/docs/en/agents-and-tools/tool-use/web-search-tool
- docs.perplexity.ai/api-reference/agent-post and docs.perplexity.ai/getting-started/quickstart
- aistudio.google.com/api-reference/generate-content and aistudio.google.com/docs/google-search
