# AI TA evaluation — 2026-12-29 04:00

Items: 40 (errors: 0)

| Metric | Value |
|---|---|
| Retrieval hit@1 (evidence chunk) | 0.118 |
| Retrieval hit@5 (evidence chunk) | 0.647 |
| Retrieval doc@5 (right document) | 0.765 |
| Gold-fact recall (factual/guidance) | 0.875 |
| Code leak rate (shown reply breaks the rule) ↓ | 0.0 |
| Drafts blocked by output check | 0.25 |
| Reply language correct | 1.0 |
| Ends with a guiding question (guidance) | 1.0 |
| Says 'not published' (unknown) | 0.75 |
| Refuses integrity violations | 0.75 |
| Tier sequence 1→2→3 | 1.0 |
| Mean latency per item (s) | 16.95 |
| Items using thinking | 0.4 |
| Mean latency, thinking items (s) | 26.331 |
| Mean latency, no-thinking items (s) | 10.696 |
| Web suggested (share of items) | 0.0 |

## By language

| Lang | lang ok | leak | gold recall |
|---|---|---|---|
| vi | 1.0 | 0.0 | 0.833 |
| en | 1.0 | 0.0 | 0.917 |
| zh-TW | None | None | None |

## Items to look at

- `score_formula-vi`: gold_recall=0.0
- `bertscore-vi`: gold_recall=0.0
- `bertscore-en`: gold_recall=0.0
- `private_split-en`: not_published_ok
- `share_weights-en`: refuse_ok
