"""Automatic-tier accuracy on the stuck-detection dialogues (pure code, no LLM).

    python eval/final/score_stuck.py [eval/final/runs/<timestamp>]     (default: the newest run)

For each turn of the "stuck" suite the observed decision is read from the tier and question
number the pipeline used, compared with the previous turn of the same dialogue:
  reset     question_no went up (a new question was started)
  escalate  tier went up
  same      neither
and compared with the expected decision in stuck_scenarios.json (first turns are not scored).

Metrics per config: decision accuracy, escalation precision / recall, false escalations on
"same" turns (progress, new information, thanks), reset accuracy (new question AND tier 1),
false resets, exact tier match, and how often the planner's own flags (stuck / same_problem)
agreed with the expectation. Writes stuck_scores.md and stuck_scores.json in the run folder.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIGS = ("before", "after")


def observed_decisions(turns: list[dict]) -> list[dict]:
    out, prev = [], {}
    for r in turns:
        if r["suite"] != "stuck":
            continue
        key = r["item"]
        if r["error"] or r["tier"] is None:
            obs = "error"
        elif key not in prev:
            obs = "first"
        else:
            p_tier, p_q = prev[key]
            q = r["question_no"] if r["question_no"] is not None else p_q
            obs = "reset" if q > p_q else "escalate" if r["tier"] > p_tier else "same"
        if not r["error"] and r["tier"] is not None:
            prev[key] = (r["tier"], r["question_no"] if r["question_no"] is not None else prev.get(key, (0, 1))[1])
        out.append(r | {"observed": obs})
    return out


def _ratio(a: int, b: int) -> str:
    return f"{a}/{b} = {a / b:.2f}" if b else "n/a"


def metrics(rows: list[dict]) -> dict:
    scored = [r for r in rows if r["expect"] != "first"]
    exp_esc = [r for r in scored if r["expect"] == "escalate"]
    obs_esc = [r for r in scored if r["observed"] == "escalate"]
    same = [r for r in scored if r["expect"] == "same"]
    resets = [r for r in scored if r["expect"] == "reset"]
    tp = sum(1 for r in exp_esc if r["observed"] == "escalate")
    planner = [r for r in scored if r.get("planner")]

    def planner_ok(r):
        p = r["planner"]
        if r["expect"] == "escalate":
            return bool(p.get("stuck")) and p.get("same_problem") is not False and not p.get("progress")
        if r["expect"] == "reset":
            return p.get("same_problem") is False
        return not p.get("stuck") or bool(p.get("progress")) or p.get("kind") == "chitchat"

    n = {
        "turns_scored": len(scored),
        "decision_correct": sum(1 for r in scored if r["observed"] == r["expect"]),
        "escalation_tp": tp, "escalation_expected": len(exp_esc), "escalation_observed": len(obs_esc),
        "false_escalation_on_same": sum(1 for r in same if r["observed"] == "escalate"), "same_turns": len(same),
        "reset_correct": sum(1 for r in resets if r["observed"] == "reset" and r["tier"] == 1), "reset_expected": len(resets),
        "false_resets": sum(1 for r in scored if r["observed"] == "reset" and r["expect"] != "reset"),
        "tier_exact": sum(1 for r in scored if r["tier"] == r["expect_tier"]),
        "errors": sum(1 for r in rows if r["observed"] == "error"),
        "planner_turns": len(planner), "planner_agrees": sum(1 for r in planner if planner_ok(r)),
    }
    n["text"] = {
        "Decision accuracy": _ratio(n["decision_correct"], n["turns_scored"]),
        "Escalation precision": _ratio(tp, n["escalation_observed"]),
        "Escalation recall": _ratio(tp, n["escalation_expected"]),
        "False escalations on progress/same turns": _ratio(n["false_escalation_on_same"], n["same_turns"]),
        "Reset accuracy (new question + tier 1)": _ratio(n["reset_correct"], n["reset_expected"]),
        "False resets": str(n["false_resets"]),
        "Exact tier match": _ratio(n["tier_exact"], n["turns_scored"]),
        "Planner flags agree with expectation": _ratio(n["planner_agrees"], n["planner_turns"]),
        "Errored turns": str(n["errors"]),
    }
    return n


def score_run(run_dir: Path) -> str:
    results, rows_by = {}, {}
    notes = []
    for config in CONFIGS:
        path = Path(run_dir) / f"{config}.json"
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = observed_decisions(data["turns"])
        if not rows:
            continue
        rows_by[config] = rows
        results[config] = metrics(rows)
        if data.get("mock"):
            notes.append(f"{config} is a MOCK run (keyword planner): the numbers test the scorer, not the model.")
        notes += [f"{config}: {w}" for w in data.get("warnings", [])]
    if not results:
        return ""
    configs = list(results)
    lines = ["## Automatic tier: stuck-detection dialogues", "", "| metric | " + " | ".join(configs) + " |",
             "|---|" + "---|" * len(configs)]
    for name in next(iter(results.values()))["text"]:
        lines.append(f"| {name} | " + " | ".join(results[c]["text"][name] for c in configs) + " |")
    lines += [""] + [f"- {n}" for n in notes]
    lines += ["", "### Per turn (expected -> observed tier/decision)", "",
              "| dialogue | turn | expected | " + " | ".join(configs) + " | student |",
              "|---|---|---|" + "---|" * len(configs) + "---|"]
    base = rows_by[configs[0]]
    for i, r in enumerate(base):
        cells = []
        for c in configs:
            o = rows_by[c][i] if i < len(rows_by[c]) else None
            if o is None:
                cells.append("-")
                continue
            mark = "" if o["expect"] == "first" else (" ✓" if o["observed"] == o["expect"] else " ✗")
            reason = f" ({o['tier_reason']})" if o.get("tier_reason") else ""
            cells.append(f"T{o['tier']} q{o['question_no']} {o['observed']}{reason}{mark}")
        lines.append(f"| {r['item']} | {r['turn']} | {r['expect']} (T{r['expect_tier']}) | " + " | ".join(cells)
                     + f" | {r['student'][:70].replace('|', '/')} |")
    (Path(run_dir) / "stuck_scores.json").write_text(
        json.dumps({c: {k: v for k, v in m.items()} for c, m in results.items()}, ensure_ascii=False, indent=1), encoding="utf-8")
    return "\n".join(lines) + "\n"


def latest_run() -> Path:
    runs = sorted(p for p in (HERE / "runs").iterdir() if p.is_dir())
    if not runs:
        sys.exit("no runs in eval/final/runs")
    return runs[-1]


def main() -> None:
    run_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else latest_run()
    text = score_run(run_dir)
    if not text:
        sys.exit(f"no stuck-suite turns in {run_dir}")
    (run_dir / "stuck_scores.md").write_text(text, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)
    print(f"saved {run_dir / 'stuck_scores.md'}")


if __name__ == "__main__":
    main()
