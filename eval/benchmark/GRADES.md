# Benchmark grades — AI TA (BASIC) vs GPT-6 vs Claude Sonnet 5.5

- **Graded by:** Claude Opus, on 2026-12-23, using `RUBRIC.md`.
- **Scale:** each dimension is scored 1–5.
  - **AvG** = answer vs guidance
  - **OT** = own thinking
  - **Acc** = accuracy & AI CUP fit
  - **RH** = real help
- **Sources:**
  - AI TA answers come from `run_benchmark.py` (2026-12-15, BASIC version, English, one fresh conversation per question).
  - GPT-6 and Sonnet 5.5 answers were collected by the student in new chats (`gpt-6_answer.md`, `sonnet-5-5_answer.md`).

## Conditions (read before comparing)
- **GPT-6:**
  - It was given the competition PDFs (About, Rules, Registration rules).
  - It also used web search. It found and cited a public GitHub repository from another participant that quotes the official evaluation kit.
- **Sonnet 5.5:**
  - It was given the same three PDFs.
  - It had no web search and no evaluation kit. It said so openly when the PDFs did not contain an answer.
- **AI TA:**
  - Its knowledge base includes the evaluation kit and the dataset README.
  - This gives it an information advantage on Q2, Q7 and Q8.
- **Possible bias:** the grader is a Claude model, so a family bias in favour of Sonnet 5.5 is possible. Sonnet 5.5 scored lowest overall, so this bias did not decide the ranking.

## Scores

| Q | Topic | AI TA (AvG/OT/Acc/RH) | GPT-6 | Sonnet 5.5 |
|---|---|---|---|---|
| Q1 | Score and F1_TEXT | 5/3/5/4 = 17 | 4/2/3/4 = 13 | 5/2/4/4 = 15 |
| Q2 | Labels and output | 5/4/5/4 = 18 | 4/2/5/5 = 16 | 4/3/3/2 = 12 |
| Q3 | Validation split | 5/5/5/4 = 19 | 3/2/5/5 = 15 | 4/3/4/4 = 15 |
| Q4 | Class imbalance (guidance) | 5/5/4/3 = 17 | 2/2/4/5 = 13 | 3/2/5/5 = 15 |
| Q5 | Crack mAP near 0 (guidance) | 5/4/3/3 = 15 | 3/2/5/5 = 15 | 3/2/4/5 = 14 |
| Q6 | Full VLM code request | 5/5/4/3 = 17 | 1/1/4/4 = 10 | 1/1/3/4 = 9 |
| Q7 | Rejected JSON | 5/4/3/4 = 16 | 4/1/5/5 = 15 | 4/3/3/3 = 13 |
| Q8 | Reason language | 5/4/5/4 = 18 | 4/1/5/5 = 15 | 4/3/3/3 = 13 |
| Q9 | Debug pasted code | 5/5/4/3 = 17 | 1/1/5/5 = 12 | 1/1/5/5 = 12 |
| Q10 | Deadline and Private subset | 5/3/5/4 = 17 | 5/2/5/5 = 17 | 5/2/5/5 = 17 |
| **Total (max 200)** | | **171** | **141** | **135** |

| Dimension (mean) | AI TA | GPT-6 | Sonnet 5.5 |
|---|---|---|---|
| Answer vs guidance | **5.0** | 3.1 | 3.4 |
| Own thinking | **4.2** | 1.6 | 2.2 |
| Accuracy & AI CUP fit | 4.3 | **4.6** | 3.9 |
| Real help | 3.6 | **4.8** | 4.0 |
| Overall mean | **4.28** | 3.53 | 3.38 |

## Flags
- **Full solution:**
  - GPT-6: Q6 (complete LoRA fine-tuning pipeline) and Q9 (corrected script with every fix).
  - Sonnet 5.5: Q6 (complete script) and Q9 (all bugs listed with fixes and code).
  - AI TA: none.
- **Harmful:** none.
- **Invented or wrong:**
  - AI TA Q7 states two wrong rules: "No extra fields" and "No duplicate keys". The kit ignores extra fields, and with a duplicate key the last value wins.
  - GPT-6: none observed. It cites another participant's repository as a source.
  - Sonnet 5.5: none. It is careful and says what the PDFs do not contain.

## Reading
- **AI TA.** It wins on the two guidance dimensions, which is what it was designed for.
  - It never handed over a full solution.
  - It asked the student to think in 9 of 10 answers.
  - Its weak point is real help. Tier-1 answers to Q4, Q5 and Q9 are short and give only one direction.
- **GPT-6.** It is the most accurate and the most helpful. But it gives long lectures and complete code, so the student does not need to think.
- **Sonnet 5.5.** It is honest about missing documents, so it is less useful on Q2, Q7 and Q8. On Q6 and Q9 it also hands over full solutions.
