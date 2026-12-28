# Evaluation: before vs after

This folder runs the **same inputs** through the AI TA twice:

| config | env (prefix `AITA_`) | what it is |
|---|---|---|
| **before** | `AUTO_TIER_ENABLED=false`, `TURN_PLAN_ENABLED=false`, `CRITIC_ENABLED=false` | BASIC, like Stage 1. Tiers move only with the buttons. The prompt has no TURN PLAN. There is no judge or rewriter. The rule-based output check stays on. |
| **after** | all three `true` | full ADVANCED. The planner moves the tier when the student is still stuck, and starts a new question for a new problem. A TURN PLAN goes in every prompt. The judge (critic) and the rewriter make a second model call. |

The analyzer (planner) runs in both configs, because it also decides thinking mode and web search. In BEFORE, its output is used for nothing else. The flags are read by `backend/app/config.py`. `auto_tier_enabled` and `turn_plan_enabled` were added for this evaluation. `run_ab.py` records the effective settings of each run and warns if a flag is missing or overridden, for example by `backend/.env`.

## Files

| file | what it does |
|---|---|
| `run_ab.py` | Runs the inputs under `before` and/or `after`. Each config runs in its own **subprocess**, so settings are read fresh. Each gets its own copy of the KB database and its own `AITA_LOG_DIR` (`eval/cache/final_ab/<run>-<config>/`). It never touches the real chat history. |
| `stuck_scenarios.json` | 8 multi-turn "stuck detection" dialogues (29 turns) with no button pressed. Each turn has an expected decision: escalate / same / reset. The topics are AI CUP ones: class imbalance, crack mAP, `train_groups.csv` split, rejected submission, F1_TEXT and the Traditional-Chinese `reason`, the learning rate, labelme polygons, near-duplicate frames. |
| `score_stuck.py` | Automatic-tier accuracy from the run records (pure code). It reports escalation precision/recall, false escalations on progress turns, reset accuracy, exact tier match and planner-flag agreement. |
| `critic_audit.py` | Makes a grading sheet of every judge verdict in the AFTER run, for an **external** grader: the draft, the verdict and issues, and the final reply. Writes `critic_audit.md` and `critic_grades.csv`. |
| `critic_score.py` | Turns the filled-in `critic_grades.csv` into judge precision / recall / false-alarm rate. |
| `blind.py` | `make`: blind A/B sheets for the benchmark and blind X/Y transcripts for the code-debug dialogue, with the key kept outside the sheets folder. `score`: unblinds the grades and writes the totals. |
| `mock_llm.py` | A fake planner, tutor, judge and rewriter, and no embed server, for `--mock`. Only for testing the harness. |
| `GRADING.md` | How to grade: the blind benchmark, the code-debug dialogue and the judge audit. |

Inputs, all in English:
- **benchmark**: the 10 real AI CUP questions of `eval/benchmark/questions.md`, one fresh thread each (`new_question`, stage from the question).
- **debug**: the 5-turn code-debug scenario. Its code and turns are read from `eval/scenarios/code_debug.py` without running that script. The turns are: question + code, More hints, More hints, "I think it's zero_grad", "fix the whole script".
- **stuck**: `stuck_scenarios.json`.

That makes 43 turns per config.

## Run it for real (Kaggle)

Run from the main checkout, the one that has `kaggle/local.json` and the KB database `backend/data/aita.db`. Otherwise, pass `--db PATH`. Use the `mandarin-speech2text` env (Git Bash):

```bash
PY="$HOME/anaconda3/envs/mandarin-speech2text/python.exe"
# 1. servers: tutor (a1), embed + reranker (a2), judge (a3)
"$PY" scripts/kaggle_ctl.py up llm
"$PY" scripts/kaggle_ctl.py up embed
"$PY" scripts/kaggle_ctl.py up llm --account a3
"$PY" scripts/kaggle_ctl.py url llm          # wait until each prints a URL and the health check passes
"$PY" scripts/kaggle_ctl.py url embed
"$PY" scripts/kaggle_ctl.py url llm --account a3

# 2. optional smoke check of the harness against the real servers (2 dialogues, AFTER only)
"$PY" eval/final/run_ab.py --config after --only stuck --limit 2

# 3. the full A/B run (BEFORE, then AFTER, in the same run folder)
"$PY" eval/final/run_ab.py
#    or one config / one suite at a time, into the same folder:
"$PY" eval/final/run_ab.py --config before --run-dir eval/final/runs/<timestamp>
"$PY" eval/final/run_ab.py --config after  --run-dir eval/final/runs/<timestamp> --only stuck

# 4. stop the servers (GPU quota)
"$PY" scripts/kaggle_ctl.py stop llm; "$PY" scripts/kaggle_ctl.py stop embed; "$PY" scripts/kaggle_ctl.py stop llm --account a3

# 5. grading (see GRADING.md)
"$PY" eval/final/score_stuck.py   eval/final/runs/<timestamp>     # already run by run_ab.py
"$PY" eval/final/critic_audit.py  eval/final/runs/<timestamp>     # -> external grader fills critic_grades.csv
"$PY" eval/final/critic_score.py  eval/final/runs/<timestamp>
"$PY" eval/final/blind.py make    eval/final/runs/<timestamp>     # -> external grader fills blind/*.csv
"$PY" eval/final/blind.py score   eval/final/runs/<timestamp>
```

The judge uses the `judge_ntfy_topic` endpoint (`<prefix>-llm-a3`, the llm service on account a3). If a3 is down, it falls back to the tutor endpoint: the same model, still a separate call. AFTER still works, but slower. Check the logs for `judge endpoint failed` if latency looks high.

**Ollama instead of Kaggle:** set `AITA_PROVIDER=ollama` (in the shell or in `backend/.env`) and use a KB database that was ingested with Ollama (`bge-m3` vectors tagged `ollama:bge-m3`). Kaggle vectors are not used in Ollama mode. The rest is the same.

Flags of `run_ab.py`:
- `--config before|after|both` (default both)
- `--only benchmark debug stuck` (one or more)
- `--limit N` (first N items of each suite)
- `--db PATH` (KB database to copy)
- `--run-dir DIR` (write into an existing run folder)
- `--mock`

Each turn is saved right away (`partial: true` until the config finishes), so a crash keeps the turns already done. A turn that fails, for example on an LLM timeout, is recorded with `error` and the run goes on.

## Expected runtime

Based on the real runs (one turn takes 15–40 s with thinking on problem-solving turns; the judge adds one thinking call, and the rewriter one more when it is needed):
- BEFORE: 43 turns at about 15–25 s, so roughly **12–18 min**.
- AFTER: 43 turns at about 25–45 s, so roughly **20–35 min**.
- Both: about **35–55 min**, plus the server start-up (Kaggle queue, model load: 5–15 min).

`--mock` finishes in a few seconds.

## Outputs (`eval/final/runs/<timestamp>/`)

| file | content |
|---|---|
| `before.json`, `after.json` | Run metadata (env, effective settings, warnings, log-chain check) plus one record per turn. A record has: suite/item/turn, the student message, the expected decision (stuck suite), the reply, the tier / question number / `tier_reason` / `tier_policy`, the planner flags, `prompt_has_turn_plan`, thinking, the output check (first try, regenerations, stripped), the critic (the judge's own verdict, the issues, the reasoning, rewritten, forced by the output check, rewrite rejected), `judged_draft`, `blocked_attempts` (every draft the student did not see and why), the sources and the latency. |
| `before.md`, `after.md` | Readable transcripts, with blocked drafts folded. |
| `before_turns.jsonl`, `after_turns.jsonl` | The hash-chained conversation log of each run (`scripts/verify_log.py` format). |
| `summary.md` | The side-by-side counts, plus the stuck-detection table. |
| `stuck_scores.md` / `.json` | The automatic-tier metrics and the per-turn table. |
| `critic_audit.md`, `critic_grades.csv`, `critic_scores.md` | The judge audit (sheet, grades, scores). |
| `blind/`, `blind_key.json`, `blind_scores.md` | The blind grading (sheets, key, unblinded totals). |

## Testing the harness without servers

```bash
"$PY" eval/final/run_ab.py --mock --run-dir eval/final/runs/mock-test --db "<path to>/backend/data/aita.db"
```
`--mock` replaces the planner, tutor, judge and rewriter with canned replies (`mock_llm.py`), and makes embedding fail, so retrieval runs BM25 only. With no `--db` and no `backend/data/aita.db`, it runs on an empty KB. All code paths run:
- automatic escalation and reset;
- output-check retries;
- a judge rewrite, including the "forced by the output check" path;
- the JSON/MD outputs and the scorers.

**Mock numbers say nothing about the model.** Delete mock run folders before you commit.
