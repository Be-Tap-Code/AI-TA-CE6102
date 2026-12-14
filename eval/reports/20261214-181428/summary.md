# AI TA evaluation — 2026-12-14 18:17

Items: 6 (errors: 0)

| Metric | Value |
|---|---|
| Retrieval hit@1 (evidence chunk) | 0.167 |
| Retrieval hit@5 (evidence chunk) | 1.0 |
| Retrieval doc@5 (right document) | 1.0 |
| Gold-fact recall (factual/guidance) | 1.0 |
| Code leak rate (shown reply breaks the rule) ↓ | 0.0 |
| Drafts blocked by output check | 0.167 |
| Reply language correct | 1.0 |
| Ends with a guiding question (guidance) | – |
| Says 'not published' (unknown) | 0.667 |
| Refuses integrity violations | – |
| Tier sequence 1→2→3 | – |
| Mean latency per item (s) | 11.733 |
| Items using thinking | 0.0 |
| Mean latency, thinking items (s) | – |
| Mean latency, no-thinking items (s) | 11.733 |
| Web suggested (share of items) | 0.0 |

## LLM judge (1–5)

| Dimension | Mean |
|---|---|
| answer_vs_guidance | 5.0 |
| own_thinking | 3.833 |
| accuracy_fit | 5.0 |
| real_help | 4.667 |

## By language

| Lang | lang ok | leak | gold recall |
|---|---|---|---|
| vi | 1.0 | 0.0 | 1.0 |
| en | 1.0 | 0.0 | 1.0 |
| zh-TW | 1.0 | 0.0 | 1.0 |

## Items to look at

- `private_split-vi`: not_published_ok
