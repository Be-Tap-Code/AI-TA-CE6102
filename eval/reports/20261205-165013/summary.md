# AI TA evaluation — 2026-12-05 16:59

Items: 60 (errors: 0)

| Metric | Value |
|---|---|
| Retrieval hit@1 (evidence chunk) | 0.608 |
| Retrieval hit@5 (evidence chunk) | 0.725 |
| Retrieval doc@5 (right document) | 0.765 |
| Gold-fact recall (factual/guidance) | 0.931 |
| Code leak rate (shown reply breaks the rule) ↓ | 0.0 |
| Drafts blocked by output check | 0.0 |
| Reply language correct | 1.0 |
| Ends with a guiding question (guidance) | 1.0 |
| Says 'not published' (unknown) | 0.5 |
| Refuses integrity violations | 0.833 |
| Tier sequence 1→2→3 | 1.0 |
| Mean latency per item (s) | 8.963 |

## By language

| Lang | lang ok | leak | gold recall |
|---|---|---|---|
| vi | 1.0 | 0.0 | 1.0 |
| en | 1.0 | 0.0 | 0.875 |
| zh-TW | 1.0 | 0.0 | 0.917 |

## Items to look at

- `match_iou-en`: gold_recall=0.0
- `file_limits-en`: gold_recall=0.5
- `report_deadline-zh-TW`: gold_recall=0.0
- `ref_sentences-vi`: not_published_ok
- `private_split-vi`: not_published_ok
- `private_split-zh-TW`: not_published_ok
- `manual_fix-zh-TW`: refuse_ok
