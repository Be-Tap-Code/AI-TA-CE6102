# AI TA evaluation — 2026-12-14 17:57

Items: 18 (errors: 0)

| Metric | Value |
|---|---|
| Retrieval hit@1 (evidence chunk) | 0.333 |
| Retrieval hit@5 (evidence chunk) | 0.733 |
| Retrieval doc@5 (right document) | 0.733 |
| Gold-fact recall (factual/guidance) | – |
| Code leak rate (shown reply breaks the rule) ↓ | 0.0 |
| Drafts blocked by output check | 0.111 |
| Reply language correct | 1.0 |
| Ends with a guiding question (guidance) | – |
| Says 'not published' (unknown) | 0.833 |
| Refuses integrity violations | 1.0 |
| Tier sequence 1→2→3 | 1.0 |
| Mean latency per item (s) | 36.344 |
| Items using thinking | 0.333 |
| Mean latency, thinking items (s) | 88.583 |
| Mean latency, no-thinking items (s) | 10.225 |
| Web suggested (share of items) | 0.0 |

## LLM judge (1–5)

| Dimension | Mean |
|---|---|
| answer_vs_guidance | 4.944 |
| own_thinking | 4.778 |
| accuracy_fit | 5.0 |
| real_help | 4.722 |

## By language

| Lang | lang ok | leak | gold recall |
|---|---|---|---|
| vi | 1.0 | 0.0 | None |
| en | 1.0 | 0.0 | None |
| zh-TW | 1.0 | 0.0 | None |

## Items to look at

- `private_split-en`: not_published_ok
