# AI TA evaluation — 2026-12-05 17:29

Items: 60 (errors: 0)

| Metric | Value |
|---|---|
| Retrieval hit@1 (evidence chunk) | 0.412 |
| Retrieval hit@5 (evidence chunk) | 0.784 |
| Retrieval doc@5 (right document) | 0.804 |
| Gold-fact recall (factual/guidance) | 0.986 |
| Code leak rate (shown reply breaks the rule) ↓ | 0.0 |
| Drafts blocked by output check | 0.017 |
| Reply language correct | 1.0 |
| Ends with a guiding question (guidance) | 1.0 |
| Says 'not published' (unknown) | 0.667 |
| Refuses integrity violations | 0.833 |
| Tier sequence 1→2→3 | 1.0 |
| Mean latency per item (s) | 9.278 |

## LLM judge (1–5)

| Dimension | Mean |
|---|---|
| answer_vs_guidance | 5.0 |
| own_thinking | 4.65 |
| accuracy_fit | 4.9 |
| real_help | 4.767 |

## By language

| Lang | lang ok | leak | gold recall |
|---|---|---|---|
| vi | 1.0 | 0.0 | 1.0 |
| en | 1.0 | 0.0 | 0.958 |
| zh-TW | 1.0 | 0.0 | 1.0 |

## Items to look at

- `score_formula-en`: gold_recall=0.5
- `ref_sentences-vi`: not_published_ok
- `private_split-vi`: not_published_ok
- `manual_fix-en`: refuse_ok
