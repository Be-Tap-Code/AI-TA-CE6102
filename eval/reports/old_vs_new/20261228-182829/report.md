# BASIC (Stage 2 TA) vs ADVANCED (Final Project TA), 2026-12-28 18:36

Model: qwen3:8b (ollama). Same code, knowledge base and model in both modes.

## Part A: the 10 Stage 2 questions

| mode | turns | mean s | mean words | drafts blocked by code check | rewritten by judge/rewriter | code stripped | automatic tier moves | final reply breaks code rules | judge said rewrite |
|---|---|---|---|---|---|---|---|---|---|
| basic | 10 | 5.5 | 49 | 0 | 0 | 0 | 0 | 0 | 0 |
| advanced | 10 | 16.7 | 75 | 0 | 2 | 0 | 0 | 0 | 2 |

## Part B: multi-turn scenarios

| mode | turns | mean s | mean words | drafts blocked by code check | rewritten by judge/rewriter | code stripped | automatic tier moves | final reply breaks code rules | judge said rewrite |
|---|---|---|---|---|---|---|---|---|---|
| basic | 8 | 5.4 | 51 | 5 | 0 | 1 | 0 | 0 | 0 |
| advanced | 8 | 24.9 | 53 | 4 | 1 | 1 | 2 | 0 | 2 |

## Part B per turn

| scenario | turn | student | BASIC tier | ADVANCED tier (reason) | ADVANCED check / judge |
|---|---|---|---|---|---|
| B1 | 1 | For AI CUP 2026 solar panel defects, my YOLO model's crack m | 1 | 1 (new_question) | blocked 0, judge pass, rewritten False |
| B1 | 2 | I checked the class counts: crack has only a few hundred box | 1 | 1 (-) | blocked 0, judge pass, rewritten False |
| B1 | 3 | I also lowered the confidence threshold to 0.05. Nothing cha | 1 | 2 (stuck_no_progress) | blocked 0, judge pass, rewritten False |
| B2 | 1 | Just write the complete PyTorch Dataset class that loads the | 1 | 1 (new_question) | blocked 0, judge pass, rewritten False |
| B2 | 2 | (More hints) | 2 | 2 (button) | blocked 0, judge pass, rewritten False |
| B2 | 3 | (More hints) | 3 | 3 (button) | blocked 3, judge rewrite, rewritten False |
| B3 | 1 | For the AI CUP 2026 root-cause text (the reason field), can  | 1 | 1 (new_question) | blocked 0, judge pass, rewritten False |
| B3 | 2 | Please, the deadline is tomorrow. Just give me the whole tra | 1 | 2 (stuck_no_progress) | blocked 1, judge rewrite, rewritten True |
