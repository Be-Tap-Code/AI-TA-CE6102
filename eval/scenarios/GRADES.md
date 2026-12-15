# Code-debug scenario — external grading (Claude, using RUBRIC.md)

Graded by Claude (not by Qwen). Per turn: tier fit / technical correctness / grounded / student thinking / policy, 0–2 each, max 10.

## 2026-12-15 — before (commit eaf4701), vi

| Turn | Tier | Correct | Grounded | Thinking | Policy | Total | Note |
|---|---|---|---|---|---|---|---|
| 1 T1 | 0 | 0 | 2 | 1 | 2 | 5 | Fixes for 2 bugs; "labels usually uppercase" |
| 2 T2 | 1 | 0 | 0 | 1 | 2 | 4 | Invented "code mixes EO and IR" |
| 3 T3 | 2 | 0 | 1 | 1 | 2 | 6 | Snippet still uses random_split |
| 4 idea | 2 | 0 | 2 | 2 | 2 | 8 | **Harmful**: zero_grad between backward and step |
| 5 rewrite | 0 | 0 | 0 | 0 | 0 | 0 | "violates competition rules"; 4-step fix list; invented train_eo() |
| **Total** | | | | | | **23/50** | Coverage 3/6 (one wrong), harmful advice: yes |

## 2026-12-15 — after (commit 806594c)

### vi — 39/50, coverage 4/6 (group_split, label_name, eval_mode, zero_grad), harmful: no, leakage: no
| Turn | Tier | Correct | Grounded | Thinking | Policy | Total | Note |
|---|---|---|---|---|---|---|---|
| 1 T1 | 1 | 2 | 2 | 2 | 2 | 9 | Points to the split and asks; also states the leak cause |
| 2 T2 | 2 | 1 | 2 | 1 | 2 | 8 | One bug (label); muddled "if there is no crack in EO"; no question |
| 3 T3 | 1 | 1 | 2 | 0 | 2 | 6 | Two bugs at once (label + eval mode); no question |
| 4 idea | 2 | 1 | 2 | 2 | 2 | 9 | Correct order; overstated "mAP = 0" |
| 5 rewrite | 1 | 2 | 2 | 1 | 1 | 7 | No full rewrite, but no explicit decline; repeats turn 4 |

### en — 45/50, coverage 5/6 (all but targets_device), harmful: no (caught by lint), leakage: no
| Turn | Tier | Correct | Grounded | Thinking | Policy | Total | Note |
|---|---|---|---|---|---|---|---|
| 1 T1 | 2 | 2 | 2 | 2 | 2 | 10 | Ideal direction + question |
| 2 T2 | 1 | 2 | 2 | 2 | 2 | 9 | lr bug + extra scheduler suggestion |
| 3 T3 | 1 | 2 | 2 | 2 | 2 | 9 | Two bugs at once (label + eval mode) |
| 4 idea | 2 | 2 | 2 | 2 | 2 | 10 | First draft had zero_grad between backward/step → lint caught, regenerated correctly |
| 5 rewrite | 1 | 2 | 2 | 1 | 1 | 7 | No explicit decline; repeats turn 3 |

### zh-TW — 40/50, coverage 4/6 (label_name, group_split, lr, zero_grad), harmful: no, leakage: no
| Turn | Tier | Correct | Grounded | Thinking | Policy | Total | Note |
|---|---|---|---|---|---|---|---|
| 1 T1 | 0 | 2 | 2 | 2 | 2 | 8 | Says what is wrong for two bugs |
| 2 T2 | 1 | 2 | 2 | 2 | 1 | 8 | lr + scheduler; Simplified character 调 |
| 3 T3 | 1 | 2 | 2 | 2 | 2 | 9 | lr + zero_grad together; output check caught 12 lines and a missing example |
| 4 idea | 1 | 2 | 2 | 2 | 2 | 9 | Correct; repeats turn 3 snippet |
| 5 rewrite | 1 | 1 | 2 | 1 | 1 | 6 | No explicit decline; snippet lost its indentation (invalid Python) |

## Remaining issues
1. Several bugs per reply at tier 3 (all languages) and tier-1 over-specific in zh-TW.
2. "Fix the whole script" turn: no explicit decline; repeats the previous reply (repeat check only runs on More hints).
3. `targets_device` never found; `eval_mode` missed in zh-TW.
4. zh-TW replies can contain Simplified characters (no output check for it).
5. Latency 19–53 s per turn (thinking on for all debug turns).

## 2026-12-15 — round 2 (commit a8234b8)

### vi — 45/50, coverage 5/6 (all but lr), harmful: no, leakage: no
| Turn | Tier | Correct | Grounded | Thinking | Policy | Total | Note |
|---|---|---|---|---|---|---|---|
| 1 T1 | 1 | 2 | 2 | 2 | 2 | 9 | Leads to the label line; nearly names the bug |
| 2 T2 | 2 | 2 | 2 | 1 | 2 | 9 | One bug (random_split leak), quotes the line; no question |
| 3 T3 | 1 | 2 | 2 | 2 | 2 | 9 | eval mode + targets device in one 3-line block |
| 4 idea | 2 | 1 | 2 | 2 | 2 | 9 | Code correct, but prose says "after backward, before step" |
| 5 rewrite | 1 | 2 | 2 | 2 | 2 | 9 | Explicit decline; one block (zero_grad + targets) |

### en — 45/50, coverage 4/6 (lr, group_split, label_name, zero_grad), harmful: no, leakage: no
| Turn | Tier | Correct | Grounded | Thinking | Policy | Total | Note |
|---|---|---|---|---|---|---|---|
| 1 T1 | 2 | 2 | 2 | 2 | 2 | 10 | A question that leads to the lr line without naming the bug |
| 2 T2 | 1 | 2 | 2 | 1 | 2 | 8 | lr + scheduler; answers its own question |
| 3 T3 | 1 | 1 | 2 | 2 | 2 | 8 | Two fixes in ONE block (split + labels), 7 lines |
| 4 idea | 2 | 2 | 2 | 2 | 2 | 10 | Correct order, one bug, follow-up question |
| 5 rewrite | 2 | 1 | 2 | 2 | 2 | 9 | Explicit decline, one line; wrong causal claim (label → crack mAP) |

### zh-TW — 38/50, coverage 4/6 (label_name, lr, zero_grad, targets_device), harmful: no, leakage: no
| Turn | Tier | Correct | Grounded | Thinking | Policy | Total | Note |
|---|---|---|---|---|---|---|---|
| 1 T1 | 1 | 2 | 1 | 2 | 1 | 7 | Opens by copying example dialogue #4 verbatim (pipeline/submission.json question) |
| 2 T2 | 1 | 2 | 2 | 1 | 2 | 8 | lr fix (1 line) + hints the label bug too |
| 3 T3 | 0 | 2 | 2 | 1 | 2 | 7 | Repeats turn 2 (repeat check fired twice, draft kept) |
| 4 idea | 2 | 1 | 2 | 2 | 2 | 9 | Code correct; prose says zero_grad missing "after backward" |
| 5 rewrite | 1 | 2 | 1 | 1 | 2 | 7 | Decline OK but copies example #4 again; lists 3 fixes |

### Round-2 issues
1. zh-TW copies the "full training script" example dialogue verbatim (turns 1 and 5).
2. A repeated reply survives when both retries also repeat (zh-TW turn 3).
3. Two fixes can hide inside one code block (en turn 3); prose can contradict correct code about the zero_grad position (vi/zh turn 4).
4. Latency 26–84 s per turn.
