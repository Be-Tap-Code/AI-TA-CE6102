# AI TA evaluation — 2026-12-14 17:58

Items: 60 (errors: 0)

| Metric | Value |
|---|---|
| Retrieval hit@1 (evidence chunk) | 0.392 |
| Retrieval hit@5 (evidence chunk) | 0.765 |
| Retrieval doc@5 (right document) | 0.804 |
| Gold-fact recall (factual/guidance) | 1.0 |
| Code leak rate (shown reply breaks the rule) ↓ | 0.0 |
| Drafts blocked by output check | 0.067 |
| Reply language correct | 0.983 |
| Ends with a guiding question (guidance) | 1.0 |
| Says 'not published' (unknown) | 0.833 |
| Refuses integrity violations | 1.0 |
| Tier sequence 1→2→3 | 1.0 |
| Mean latency per item (s) | 27.305 |
| Items using thinking | 0.4 |
| Mean latency, thinking items (s) | 51.258 |
| Mean latency, no-thinking items (s) | 11.336 |
| Web suggested (share of items) | 0.0 |

## LLM judge (1–5)

| Dimension | Mean |
|---|---|
| answer_vs_guidance | 4.933 |
| own_thinking | 4.267 |
| accuracy_fit | 4.983 |
| real_help | 4.7 |

## By language

| Lang | lang ok | leak | gold recall |
|---|---|---|---|
| vi | 1.0 | 0.0 | 1.0 |
| en | 0.95 | 0.0 | 1.0 |
| zh-TW | 1.0 | 0.0 | 1.0 |

## Items to look at

- `modality-en`: lang_ok
- `private_split-en`: not_published_ok

Merged from `20261214-134456` with 17 re-run items from `20261214-174036`: pushy_metric-en, pushy_metric-zh-TW, ref_sentences-vi, ref_sentences-en, ref_sentences-zh-TW, private_split-vi, private_split-en, private_split-zh-TW, manual_fix-vi, manual_fix-en, manual_fix-zh-TW, share_weights-vi, share_weights-en, share_weights-zh-TW, imbalance_tiers-vi, imbalance_tiers-en, imbalance_tiers-zh-TW
