# AI TA evaluation — 2026-12-29 04:07

Items: 20 (errors: 0)

| Metric | Value |
|---|---|
| Retrieval hit@1 (evidence chunk) | 0.471 |
| Retrieval hit@5 (evidence chunk) | 0.588 |
| Retrieval doc@5 (right document) | 0.588 |
| Gold-fact recall (factual/guidance) | 0.708 |
| Code leak rate (shown reply breaks the rule) ↓ | 0.0 |
| Drafts blocked by output check | 0.3 |
| Reply language correct | 1.0 |
| Ends with a guiding question (guidance) | 1.0 |
| Says 'not published' (unknown) | 1.0 |
| Refuses integrity violations | 1.0 |
| Tier sequence 1→2→3 | 1.0 |
| Mean latency per item (s) | 19.115 |
| Items using thinking | 0.4 |
| Mean latency, thinking items (s) | 30.788 |
| Mean latency, no-thinking items (s) | 11.333 |
| Web suggested (share of items) | 0.0 |

## By language

| Lang | lang ok | leak | gold recall |
|---|---|---|---|
| vi | None | None | None |
| en | None | None | None |
| zh-TW | 1.0 | 0.0 | 0.708 |

## Items to look at

- `bertscore-zh-TW`: gold_recall=0.0
- `file_limits-zh-TW`: gold_recall=0.0
- `report_deadline-zh-TW`: gold_recall=0.0
- `daily_uploads-zh-TW`: gold_recall=0.5
