## Judge (critic) quality, graded externally

Graded verdicts: 43 of 43

| | draft has a problem | draft is fine |
|---|---|---|
| judge: rewrite | 9 (caught) | 4 (false alarm) |
| judge: pass | 12 (missed) | 18 (correct pass) |

| metric | value |
|---|---|
| Precision (rewrite verdicts that were right) | 9/13 = 0.69 |
| Recall (problems caught) | 9/21 = 0.43 |
| F1 | 0.53 |
| False-alarm rate (fine drafts sent to rewrite) | 4/22 = 0.18 |
| Accuracy | 27/43 = 0.63 |
| Rewrite verdicts whose issues were all real (judge_issues_valid = y) | 6/13 = 0.46 |

- judge_issues_valid on rewrite verdicts: {'n': 4, 'y': 6, 'partial': 3}
- rewrite_better on rewritten replies: {'n': 4, 'y': 6, 'same': 3}
- problem types the judge missed: {'error': 8, 'tier': 5, 'ungrounded': 1}
