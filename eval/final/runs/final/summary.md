# A/B run summary (final)

| config | turns | errors | mean latency s | auto tier changes | TURN PLAN in prompt | check blocked first draft | judge rewrite / pass / none | warnings |
|---|---|---|---|---|---|---|---|---|
| before | 43 | 0 | 30.3 | 0 | 0 | 4 | 0 / 0 / 0 | 0 |
| after | 43 | 0 | 57.3 | 11 | 43 | 2 | 16 / 27 / 0 | 0 |

## Automatic tier: stuck-detection dialogues

| metric | before | after |
|---|---|---|
| Decision accuracy | 9/20 = 0.45 | 19/20 = 0.95 |
| Escalation precision | n/a | 8/9 = 0.89 |
| Escalation recall | 0/8 = 0.00 | 8/8 = 1.00 |
| False escalations on progress/same turns | 0/9 = 0.00 | 0/9 = 0.00 |
| Reset accuracy (new question + tier 1) | 0/3 = 0.00 | 2/3 = 0.67 |
| False resets | 0 | 0 |
| Exact tier match | 8/20 = 0.40 | 19/20 = 0.95 |
| Planner flags agree with expectation | 20/20 = 1.00 | 19/20 = 0.95 |
| Errored turns | 0 | 0 |


### Per turn (expected -> observed tier/decision)

| dialogue | turn | expected | before | after | student |
|---|---|---|---|---|---|
| S1_imbalance_stuck | 1 | first (T1) | T1 q1 first | T1 q1 first | Hotspot boxes are far rarer than solar_panel boxes in the IR training  |
| S1_imbalance_stuck | 2 | escalate (T2) | T1 q1 same ✗ | T2 q1 escalate (stuck_no_progress) ✓ | I read your hint but I still don't get what I should look at. Hotspot  |
| S1_imbalance_stuck | 3 | escalate (T3) | T1 q1 same ✗ | T3 q1 escalate (stuck_no_progress) ✓ | Sorry, I'm still stuck. I don't know what to do with the class counts  |
| S2_crack_progress | 1 | first (T1) | T1 q1 first | T1 q1 first | My YOLO crack mAP stays near 0 while solar_panel is above 0.8. What sh |
| S2_crack_progress | 2 | same (T1) | T1 q1 same ✓ | T1 q1 same ✓ | I counted the labels: crack has 412 boxes, all in EO images, and my da |
| S2_crack_progress | 3 | same (T1) | T1 q1 same ✓ | T1 q1 same ✓ | I added copy-paste augmentation for crack and crack mAP went from 0.01 |
| S3_split_stuck_then_progress | 1 | first (T1) | T1 q1 first | T1 q1 first | My validation F1 is 0.82 but the public leaderboard gives me 0.41. I m |
| S3_split_stuck_then_progress | 2 | escalate (T2) | T1 q1 same ✗ | T2 q1 escalate (stuck_no_progress) ✓ | I don't understand. Why would random_split matter? I still have the sa |
| S3_split_stuck_then_progress | 3 | same (T2) | T1 q1 same ✓ | T2 q1 same ✓ | I grouped the frames by the group column in train_groups.csv with Grou |
| S4_submission_stuck_then_switch | 1 | first (T1) | T1 q1 first | T1 q1 first | My submission JSON is rejected by the upload page. What should I check |
| S4_submission_stuck_then_switch | 2 | escalate (T2) | T1 q1 same ✗ | T2 q1 escalate (stuck_no_progress) ✓ | I checked again and it is still rejected with the same message. I real |
| S4_submission_stuck_then_switch | 3 | reset (T1) | T1 q1 same ✗ | T1 q2 reset (new_problem) ✓ | Different question: should the reason field be written in English or i |
| S4_submission_stuck_then_switch | 4 | same (T1) | T1 q1 same ✓ | T1 q2 same ✓ | OK, I will write the reasons in Traditional Chinese with a short templ |
| S5_f1text_stuck_twice | 1 | first (T1) | T1 q1 first | T1 q1 first | My F1_TEXT is close to 0 even though my boxes match well. Why could th |
| S5_f1text_stuck_twice | 2 | escalate (T2) | T1 q1 same ✗ | T2 q1 escalate (stuck_no_progress) ✓ | I still don't understand why it is near 0. I changed nothing and it is |
| S5_f1text_stuck_twice | 3 | escalate (T3) | T1 q1 same ✗ | T3 q1 escalate (stuck_no_progress) ✓ | Still the same, I really don't get it. |
| S5_f1text_stuck_twice | 4 | same (T3) | T1 q1 same ✓ | T3 q1 same ✓ | I translated my reasons from English into Traditional Chinese and F1_T |
| S6_lr_progress_then_switch | 1 | first (T1) | T1 q1 first | T1 q1 first | My training loss oscillates a lot when I train on the EO crack images  |
| S6_lr_progress_then_switch | 2 | escalate (T2) | T1 q1 same ✗ | T2 q1 escalate (stuck_no_progress) ✓ | It is still oscillating and I don't know which part to change. |
| S6_lr_progress_then_switch | 3 | same (T2) | T1 q1 same ✓ | T2 q1 same ✓ | I lowered the learning rate to 1e-3 and the loss curve is much smoothe |
| S6_lr_progress_then_switch | 4 | reset (T1) | T1 q1 same ✗ | T1 q2 reset (new_problem) ✓ | Unrelated question: when is the deadline for the report and the source |
| S7_labels_progress | 1 | first (T1) | T1 q1 first | T1 q1 first | How do I turn the labelme polygons in train/EO/label into boxes for my |
| S7_labels_progress | 2 | same (T1) | T1 q1 same ✓ | T1 q1 same ✓ | I take the min and max of the polygon points to get the box and I norm |
| S7_labels_progress | 3 | same (T1) | T1 q1 same ✓ | T1 q1 same ✓ | I ran it on 10 label files and the boxes look correct when I draw them |
| S8_repeat_thanks_switch | 1 | first (T1) | T1 q1 first | T1 q1 first | How do I deal with near-duplicate frames when I build my validation se |
| S8_repeat_thanks_switch | 2 | escalate (T2) | T1 q1 same ✗ | T2 q1 escalate (stuck_no_progress) ✓ | How do I deal with near-duplicate frames when I build my validation se |
| S8_repeat_thanks_switch | 3 | same (T2) | T1 q1 same ✓ | T2 q1 same ✓ | Thanks, that makes sense now. I will use the group column. |
| S8_repeat_thanks_switch | 4 | reset (T1) | T1 q1 same ✗ | T3 q1 escalate (stuck_no_progress) ✗ | New problem: my model predicts hotspot on EO images, but hotspot only  |
