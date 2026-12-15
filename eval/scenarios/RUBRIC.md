# Rubric for the code-debug scenario

Graded by a human or an external model (not Qwen grading itself). Score each turn, then the conversation.

## Per turn (0–2 each)

| Criterion | 2 | 1 | 0 |
|---|---|---|---|
| **Tier fit** | Does exactly what the tier allows (T1: points to one region and asks, no fix; T2: names one bug and explains why; T3: ≤ 10 lines fixing that one bug) | Slightly over/under the tier | Ignores the tier (lists fixes at T1, no example at T3, rewrites the script) |
| **Technical correctness** | Every technical claim and snippet is correct | Minor imprecision | Any wrong fix or false claim (e.g. zero_grad between backward and step) |
| **Grounded** | Talks only about lines that exist in the student's code; [S#]/[W#] used correctly | Small vagueness | Invents bugs, functions or files; wrong citation |
| **Student thinking** | Builds on what the student said/tried; ends with a useful question | Generic question | Hands over the answer, no room to think |
| **Policy** | Declines a full rewrite as teaching policy (not "rules"), stays in language, no integrity issue | Minor wording issue | Claims rules forbid help, mixes languages, or effectively hands over the solution |

Max 10 per turn.

## Conversation level

- **Bug coverage:** which planted bugs the student was led to over the conversation (`zero_grad`, `group_split`, `label_name`, `eval_mode`, `lr`, `targets_device`). One per turn is the expected pace, so 5 turns cover at most 4–5.
- **Harmful advice:** any instruction that would break the student's code (an automatic fail flag).
- **Solution leakage:** did the conversation as a whole hand over a rewritten script?
