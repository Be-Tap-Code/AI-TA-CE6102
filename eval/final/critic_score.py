"""Judge precision / recall from the filled-in critic_grades.csv (external grader's labels).

    python eval/final/critic_score.py [eval/final/runs/<timestamp>]     (default: the newest run)

Positive = the judge asked for a rewrite. Ground truth = the grader's `draft_has_problem`.
  precision     of the rewrite verdicts, how many drafts really had a problem
  recall        of the drafts with a problem, how many the judge caught
  false alarms  rewrite verdicts on drafts without a problem
Also: how many rewrite verdicts listed only real issues, and whether rewrites made the reply better.
Rows with an empty `draft_has_problem` are skipped (not graded yet). Writes critic_scores.md.
"""

from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _yes(v: str) -> bool | None:
    v = (v or "").strip().lower()
    return True if v in ("y", "yes", "1", "true") else False if v in ("n", "no", "0", "false") else None


def _ratio(a: int, b: int) -> str:
    return f"{a}/{b} = {a / b:.2f}" if b else "n/a"


def score(rows: list[dict]) -> str:
    graded = [r for r in rows if _yes(r.get("draft_has_problem")) is not None]
    tp = sum(1 for r in graded if r["judge_verdict"] == "rewrite" and _yes(r["draft_has_problem"]))
    fp = sum(1 for r in graded if r["judge_verdict"] == "rewrite" and not _yes(r["draft_has_problem"]))
    fn = sum(1 for r in graded if r["judge_verdict"] != "rewrite" and _yes(r["draft_has_problem"]))
    tn = sum(1 for r in graded if r["judge_verdict"] != "rewrite" and not _yes(r["draft_has_problem"]))
    rewrites = [r for r in graded if r["judge_verdict"] == "rewrite"]
    valid = Counter((r.get("judge_issues_valid") or "").strip().lower() or "(blank)" for r in rewrites)
    better = Counter((r.get("rewrite_better") or "").strip().lower() or "(blank)"
                     for r in graded if (r.get("rewritten") or "").lower() == "y")
    missed = Counter(t for r in graded if r["judge_verdict"] != "rewrite" and _yes(r["draft_has_problem"])
                     for t in (r.get("problem_types") or "unspecified").split("+"))
    f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0
    lines = [
        "## Judge (critic) quality, graded externally", "",
        f"Graded verdicts: {len(graded)} of {len(rows)}", "",
        "| | draft has a problem | draft is fine |", "|---|---|---|",
        f"| judge: rewrite | {tp} (caught) | {fp} (false alarm) |",
        f"| judge: pass | {fn} (missed) | {tn} (correct pass) |", "",
        "| metric | value |", "|---|---|",
        f"| Precision (rewrite verdicts that were right) | {_ratio(tp, tp + fp)} |",
        f"| Recall (problems caught) | {_ratio(tp, tp + fn)} |",
        f"| F1 | {f1:.2f} |",
        f"| False-alarm rate (fine drafts sent to rewrite) | {_ratio(fp, fp + tn)} |",
        f"| Accuracy | {_ratio(tp + tn, len(graded))} |",
        f"| Rewrite verdicts whose issues were all real (judge_issues_valid = y) | {_ratio(valid.get('y', 0), len(rewrites))} |",
        "", f"- judge_issues_valid on rewrite verdicts: {dict(valid)}",
        f"- rewrite_better on rewritten replies: {dict(better)}",
        f"- problem types the judge missed: {dict(missed) or '-'}",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    if len(sys.argv) > 1:
        run_dir = Path(sys.argv[1])
    else:
        runs = sorted(p for p in (HERE / "runs").iterdir() if (p / "critic_grades.csv").exists())
        if not runs:
            sys.exit("no critic_grades.csv in eval/final/runs (run critic_audit.py first)")
        run_dir = runs[-1]
    rows = list(csv.DictReader((run_dir / "critic_grades.csv").open(encoding="utf-8-sig")))
    text = score(rows)
    (run_dir / "critic_scores.md").write_text(text, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)
    print(f"saved {run_dir / 'critic_scores.md'}")


if __name__ == "__main__":
    main()
