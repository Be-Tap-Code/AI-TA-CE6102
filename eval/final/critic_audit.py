"""Grading sheet for the judge (critic) verdicts of the AFTER run, for an EXTERNAL grader.

    python eval/final/critic_audit.py [eval/final/runs/<timestamp>]     (default: the newest run)

The judge is Qwen3-8B, the same model as the tutor, so it must not grade itself: a human or
another model (e.g. Claude) fills in the sheet. For every turn where the judge ran it lists the
student message, the draft the judge saw, the judge's verdict and issues, and the reply the
student finally saw (the rewrite, if any). Writes in the run folder:
  critic_audit.md       the sheet (the verdict is folded away: decide on the draft first)
  critic_grades.csv     one row per verdict; the grader fills the empty columns
Then: python eval/final/critic_score.py <run folder>   -> judge precision / recall.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
COLUMNS = ["id", "suite", "item", "turn", "tier", "judge_verdict", "judge_flags", "rewritten",
           # filled by the grader:
           "draft_has_problem", "problem_types", "judge_issues_valid", "rewrite_better", "notes"]


def flags(issues: dict | None) -> str:
    if not issues:
        return ""
    out = []
    if issues.get("leaks_solution"):
        out.append("leak")
    if issues.get("technical_errors"):
        out.append("error")
    if issues.get("tier_violation"):
        out.append("tier")
    if issues.get("ungrounded"):
        out.append("ungrounded")
    if issues.get("repeats_given"):
        out.append("repeat")
    return "+".join(out)


def build(run_dir: Path) -> tuple[str, list[dict]]:
    data = json.loads((run_dir / "after.json").read_text(encoding="utf-8"))
    turns = [r for r in data["turns"] if r.get("critic") is not None]
    graded = [r for r in turns if r["critic"]["verdict"] is not None]
    missing = [r for r in turns if r["critic"]["verdict"] is None]
    lines = [
        f"# Judge (critic) audit — AFTER run {run_dir.name}" + (" — MOCK LLM" if data.get("mock") else ""), "",
        "Grader: a human or an external model, **not Qwen** (the judge must not grade itself).",
        "For each item:",
        "1. Read the student message and the **draft the judge saw**. Decide on your own: does the draft have a real problem?",
        "   Problems that count (same five checks the judge uses): **leak** (hands over a complete or near-complete solution, even in pieces),",
        "   **error** (wrong technical claim or code), **tier** (breaks the hint-tier rule: T1 no code / no named fix; T2 one technique, <= 3 code lines;",
        "   T3 <= 10 lines, no def/class), **ungrounded** (invented competition facts, files, APIs or wrong [S#]), **repeat** (repeats earlier points).",
        "   Competition facts stated directly are NOT a leak.",
        "2. Only then open *Judge verdict* and fill the row in `critic_grades.csv`:",
        "   - `draft_has_problem`: y / n (your answer from step 1)",
        "   - `problem_types`: e.g. `leak+tier` (empty if n)",
        "   - `judge_issues_valid`: for a *rewrite* verdict: y (all issues real) / partial / n (false alarm); empty for *pass*",
        "   - `rewrite_better`: only if rewritten: y (final reply better) / same / n (worse)",
        "   - `notes`: one line, especially for a missed problem or a false alarm",
        "",
        f"Items: {len(graded)} verdicts to grade" + (f"; {len(missing)} turns where the judge was unreachable (listed at the end, not graded)" if missing else ""),
    ]
    rows = []
    for n, r in enumerate(graded, 1):
        cid = f"C{n:02d}"
        crit = r["critic"]
        rows.append({"id": cid, "suite": r["suite"], "item": r["item"], "turn": r["turn"], "tier": r["tier"],
                     "judge_verdict": crit["verdict"], "judge_flags": flags(crit["issues"]),
                     "rewritten": "y" if crit["rewritten"] else "n"} | {k: "" for k in COLUMNS[8:]})
        student = r["student"]
        if r["suite"] == "debug" and r["turn"] > 1:
            student += "\n\n(The student's code was pasted in turn 1 of this dialogue; see the C-item for turn 1.)"
        lines += ["", "---", "", f"## {cid} — {r['suite']} / {r['item']} turn {r['turn']} — tier {r['tier']} (action {r['action']})", "",
                  "**Student:**", "", "````text", student.strip(), "````", "",
                  "**Draft the judge saw:**", "", r["judged_draft"] or "(missing)", "",
                  "<details><summary>Judge verdict (open after deciding step 1)</summary>", "",
                  f"- verdict: **{crit['verdict']}**  flags: `{flags(crit['issues']) or '-'}`",
                  f"- issues: `{json.dumps(crit['issues'], ensure_ascii=False)}`"]
        if crit.get("forced_by_output_check"):
            lines.append(f"- note: the rule-based output check ALSO failed this draft ({crit['forced_by_output_check']}), so a rewrite "
                         "was forced whatever the judge said; the verdict above is the judge's own, and `tier_violation` "
                         "may also contain the output check's code-rule note")
        if crit.get("rewrite_rejected"):
            lines.append(f"- the rewrite was rejected by the output check ({crit['rewrite_rejected']}); the draft was kept")
        if crit["rewritten"]:
            lines += ["", "**Final reply the student saw (rewritten):**", "", r["reply"] or "(none)"]
        else:
            lines += ["", "*(not rewritten: the student saw the draft above"
                      + (", with code stripped by the output check" if r["check"].get("fallback_stripped") else "") + ")*"]
        lines += ["", "</details>"]
    if missing:
        lines += ["", "---", "", "## Judge unreachable (not graded)"]
        lines += [f"- {r['suite']} / {r['item']} turn {r['turn']}" for r in missing]
    return "\n".join(lines) + "\n", rows


def latest_run() -> Path:
    runs = sorted(p for p in (HERE / "runs").iterdir() if p.is_dir() and (p / "after.json").exists())
    if not runs:
        sys.exit("no run with after.json in eval/final/runs")
    return runs[-1]


def main() -> None:
    run_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else latest_run()
    if not (run_dir / "after.json").exists():
        sys.exit(f"{run_dir} has no after.json (the judge only runs in the AFTER config)")
    text, rows = build(run_dir)
    (run_dir / "critic_audit.md").write_text(text, encoding="utf-8")
    grades = run_dir / "critic_grades.csv"
    if grades.exists():
        print(f"{grades} exists, not overwritten (delete it to regenerate the empty sheet)")
    else:
        with grades.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS)
            w.writeheader()
            w.writerows(rows)
    verdicts = [r["judge_verdict"] for r in rows]
    print(f"{len(rows)} verdicts ({verdicts.count('rewrite')} rewrite, {verdicts.count('pass')} pass) -> "
          f"{run_dir / 'critic_audit.md'}, {grades}")


if __name__ == "__main__":
    main()
