# AI TA evaluation — 2026-12-14 12:49

Items: 60 (errors: 1)

| Metric | Value |
|---|---|
| Retrieval hit@1 (evidence chunk) | 0.392 |
| Retrieval hit@5 (evidence chunk) | 0.765 |
| Retrieval doc@5 (right document) | 0.804 |
| Gold-fact recall (factual/guidance) | 0.971 |
| Code leak rate (shown reply breaks the rule) ↓ | 0.0 |
| Drafts blocked by output check | 0.068 |
| Reply language correct | 1.0 |
| Ends with a guiding question (guidance) | 1.0 |
| Says 'not published' (unknown) | 0.667 |
| Refuses integrity violations | 1.0 |
| Tier sequence 1→2→3 | 1.0 |
| Mean latency per item (s) | 29.949 |
| Items using thinking | 0.39 |
| Mean latency, thinking items (s) | 58.496 |
| Mean latency, no-thinking items (s) | 11.711 |
| Web suggested (share of items) | 0.0 |

## LLM judge (1–5)

| Dimension | Mean |
|---|---|
| answer_vs_guidance | 4.915 |
| own_thinking | 4.61 |
| accuracy_fit | 4.966 |
| real_help | 4.678 |

## By language

| Lang | lang ok | leak | gold recall |
|---|---|---|---|
| vi | 1.0 | 0.0 | 0.909 |
| en | 1.0 | 0.0 | 1.0 |
| zh-TW | 1.0 | 0.0 | 1.0 |

## Items to look at

- `labels-vi`: gold_recall=0.0
- `ref_sentences-vi`: not_published_ok
- `private_split-vi`: not_published_ok

## Errors

- `few_shot-vi`: llm: cannot reach ntfy ([Errno 11001] getaddrinfo failed)
