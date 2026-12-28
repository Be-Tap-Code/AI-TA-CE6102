## Judge (critic) quality, graded externally

Graded verdicts: 43 of 43

| | draft has a problem | draft is fine |
|---|---|---|
| judge: rewrite | 13 (caught) | 3 (false alarm) |
| judge: pass | 12 (missed) | 15 (correct pass) |

| metric | value |
|---|---|
| Precision (rewrite verdicts that were right) | 13/16 = 0.81 |
| Recall (problems caught) | 13/25 = 0.52 |
| F1 | 0.63 |
| False-alarm rate (fine drafts sent to rewrite) | 3/18 = 0.17 |
| Accuracy | 28/43 = 0.65 |
| Rewrite verdicts whose issues were all real (judge_issues_valid = y) | 7/16 = 0.44 |

- judge_issues_valid on rewrite verdicts: {'n': 6, 'partial': 3, 'y': 7}
- rewrite_better on rewritten replies: {'n': 7, 'y': 4, 'same': 5}
- problem types the judge missed: {'error': 3, 'tier': 7, 'ungrounded': 3, 'repeat': 2}
