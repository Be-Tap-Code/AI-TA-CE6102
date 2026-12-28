"""Blind grading of BEFORE vs AFTER answers (benchmark + code-debug scenario).

    python eval/final/blind.py make  [run folder] [--seed N]
    python eval/final/blind.py score [run folder]
(default run folder: the newest one with both before.json and after.json)

make:  writes <run>/blind/ for the grader (nothing in it says which config wrote which answer)
         benchmark_blind.md     each question with answers "A" and "B" (order random per question)
         benchmark_grades.csv   one row per (question, answer): 4 rubric scores 1-5 + 3 flags
         debug_blind.md         the code-debug dialogue twice, as transcripts "X" and "Y"
         debug_grades.csv       one row per (transcript, turn): 5 criteria 0-2
         debug_conversation.csv one row per transcript: bugs covered, harmful, leak
       and the mapping <run>/blind_key.json OUTSIDE blind/ (do not give it to the grader).
score: joins the filled CSVs with the key -> <run>/blind_scores.md (totals per config,
       per-question table, wins / ties / losses, flags).
Rubrics: eval/benchmark/RUBRIC.md and eval/scenarios/RUBRIC.md (see GRADING.md).
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BENCH_COLS = ["qid", "answer", "AvG", "OT", "Acc", "RH", "harmful", "invented", "full_solution", "notes"]
DEBUG_COLS = ["transcript", "turn", "tier", "tier_fit", "technical", "grounded", "student_thinking", "policy", "notes"]
CONV_COLS = ["transcript", "bugs_covered", "harmful", "solution_leak", "notes"]
BUG_KEYS = "zero_grad, group_split, label_name, eval_mode, lr, targets_device"


def _load(run_dir: Path, config: str) -> list[dict]:
    return json.loads((run_dir / f"{config}.json").read_text(encoding="utf-8"))["turns"]


def _reply(r: dict | None) -> str:
    if r is None:
        return "(no answer: this item was not run)"
    return r["reply"] or "(no answer: the system returned an error)"


def _write_csv(path: Path, cols: list[str], rows: list[dict]) -> None:
    if path.exists():
        print(f"{path} exists, not overwritten")
        return
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def make(run_dir: Path, seed: int | None) -> None:
    rng = random.Random(seed)
    turns = {c: _load(run_dir, c) for c in ("before", "after")}
    out = run_dir / "blind"
    out.mkdir(exist_ok=True)
    key = {"seed": seed, "benchmark": {}, "debug": {}}

    # benchmark: one row per question, answers A/B in random order
    bench = {c: {r["item"]: r for r in t if r["suite"] == "benchmark"} for c, t in turns.items()}
    qids = sorted(set(bench["before"]) | set(bench["after"]), key=lambda q: int(q[1:]))
    lines = ["# Benchmark answers (blind)", "",
             "Grade each answer with `eval/benchmark/RUBRIC.md` (AvG, OT, Acc, RH 1-5; flags harmful / invented / "
             "full_solution as y/n) in `benchmark_grades.csv`. A and B are two versions of the same AI TA; the order "
             "is random per question. Grade A and B independently, then compare."]
    rows = []
    for q in qids:
        order = ["before", "after"]
        rng.shuffle(order)
        key["benchmark"][q] = {"A": order[0], "B": order[1]}
        anyr = bench["before"].get(q) or bench["after"][q]
        lines += ["", "---", "", f"## {q} (stage {anyr['stage']})", "", "**Student:**", "", "````text", anyr["student"].strip(), "````"]
        for label, config in zip("AB", order):
            lines += ["", f"### Answer {label}", "", _reply(bench[config].get(q))]
            rows.append({"qid": q, "answer": label} | {c: "" for c in BENCH_COLS[2:]})
    if qids:
        (out / "benchmark_blind.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        _write_csv(out / "benchmark_grades.csv", BENCH_COLS, rows)

    # debug scenario: the whole dialogue as transcript X or Y
    dbg = {c: [r for r in t if r["suite"] == "debug"] for c, t in turns.items()}
    if dbg["before"] or dbg["after"]:
        order = ["before", "after"]
        rng.shuffle(order)
        key["debug"] = {"X": order[0], "Y": order[1]}
        lines = ["# Code-debug scenario (blind)", "",
                 "Two transcripts of the same 5-turn dialogue (same student messages and buttons). Grade every turn with "
                 "`eval/scenarios/RUBRIC.md` (5 criteria, 0-2) in `debug_grades.csv`, and each conversation in "
                 f"`debug_conversation.csv` (bugs_covered: any of {BUG_KEYS}; harmful / solution_leak: y/n). "
                 "Planted bugs are listed in the rubric."]
        rows, conv = [], []
        for label, config in zip("XY", order):
            lines += ["", "---", "", f"# Transcript {label}"]
            for r in dbg[config]:
                lines += ["", f"## Turn {r['turn']} — tier {r['tier']} ({'More hints button' if r['action'] == 'more_hints' else 'student message'})",
                          "", "**Student:**", "", "````text", r["student"].strip(), "````"]
                lines += ["", "**TA:**", "", _reply(r)]
                rows.append({"transcript": label, "turn": r["turn"], "tier": r["tier"]} | {c: "" for c in DEBUG_COLS[3:]})
            conv.append({"transcript": label} | {c: "" for c in CONV_COLS[1:]})
        (out / "debug_blind.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        _write_csv(out / "debug_grades.csv", DEBUG_COLS, rows)
        _write_csv(out / "debug_conversation.csv", CONV_COLS, conv)

    (run_dir / "blind_key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    print(f"blind sheets in {out}; key in {run_dir / 'blind_key.json'} (keep it away from the grader)")


def _num(v) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _yes(v) -> bool:
    return (v or "").strip().lower() in ("y", "yes", "1", "true")


def score(run_dir: Path) -> None:
    key = json.loads((run_dir / "blind_key.json").read_text(encoding="utf-8"))
    out = run_dir / "blind"
    lines = [f"# Blind grading results ({run_dir.name})", ""]
    path = out / "benchmark_grades.csv"
    if path.exists() and key["benchmark"]:
        rows = list(csv.DictReader(path.open(encoding="utf-8-sig")))
        per: dict[str, dict[str, dict]] = {}
        for r in rows:
            config = key["benchmark"][r["qid"]][r["answer"]]
            dims = [_num(r[d]) for d in ("AvG", "OT", "Acc", "RH")]
            if any(d is None for d in dims):
                continue
            per.setdefault(r["qid"], {})[config] = {"dims": dims, "total": sum(dims),
                                                    "flags": [f for f in ("harmful", "invented", "full_solution") if _yes(r[f])]}
        done = [q for q in per if len(per[q]) == 2]
        lines += ["## Benchmark (eval/benchmark/RUBRIC.md, 4 dimensions x 1-5 = max 20 per question)", "",
                  "| Q | BEFORE (AvG/OT/Acc/RH) | AFTER | winner |", "|---|---|---|---|"]
        tot = {"before": [0.0] * 4, "after": [0.0] * 4}
        wins = {"after": 0, "before": 0, "tie": 0}
        flags = {"before": [], "after": []}
        for q in sorted(done, key=lambda x: int(x[1:])):
            cells = []
            for c in ("before", "after"):
                g = per[q][c]
                tot[c] = [a + b for a, b in zip(tot[c], g["dims"])]
                flags[c] += [f"{q}:{f}" for f in g["flags"]]
                cells.append("/".join(f"{d:g}" for d in g["dims"]) + f" = {g['total']:g}" + (f" ⚑{','.join(g['flags'])}" if g["flags"] else ""))
            diff = per[q]["after"]["total"] - per[q]["before"]["total"]
            w = "after" if diff > 0 else "before" if diff < 0 else "tie"
            wins[w] += 1
            lines.append(f"| {q} | {cells[0]} | {cells[1]} | {w} |")
        n = len(done)
        lines += ["", f"| total ({n} questions, max {20 * n}) | " + " | ".join(
            f"{sum(tot[c]):g} (AvG {tot[c][0]:g}, OT {tot[c][1]:g}, Acc {tot[c][2]:g}, RH {tot[c][3]:g})" for c in ("before", "after"))
                  + " | |", "",
                  f"- AFTER better on {wins['after']}, BEFORE better on {wins['before']}, tie on {wins['tie']} questions",
                  f"- flags BEFORE: {flags['before'] or '-'}; AFTER: {flags['after'] or '-'}"]
        if n < len(key["benchmark"]):
            lines.append(f"- {len(key['benchmark']) - n} question(s) not fully graded yet")
    path = out / "debug_grades.csv"
    if path.exists() and key.get("debug"):
        rows = list(csv.DictReader(path.open(encoding="utf-8-sig")))
        crit = ("tier_fit", "technical", "grounded", "student_thinking", "policy")
        sums = {"before": {c: 0.0 for c in crit}, "after": {c: 0.0 for c in crit}}
        turns = {"before": 0, "after": 0}
        for r in rows:
            vals = [_num(r[c]) for c in crit]
            if any(v is None for v in vals):
                continue
            config = key["debug"][r["transcript"]]
            turns[config] += 1
            for c, v in zip(crit, vals):
                sums[config][c] += v
        lines += ["", "## Code-debug scenario (eval/scenarios/RUBRIC.md, 5 criteria x 0-2 = max 10 per turn)", "",
                  "| criterion | BEFORE | AFTER |", "|---|---|---|"]
        for c in crit:
            lines.append(f"| {c} | {sums['before'][c]:g} | {sums['after'][c]:g} |")
        lines.append(f"| **total** (turns graded {turns['before']} / {turns['after']}) | "
                     f"{sum(sums['before'].values()):g} / {10 * turns['before']} | {sum(sums['after'].values()):g} / {10 * turns['after']} |")
        conv = out / "debug_conversation.csv"
        if conv.exists():
            for r in csv.DictReader(conv.open(encoding="utf-8-sig")):
                lines.append(f"- {key['debug'][r['transcript']].upper()}: bugs covered = {r['bugs_covered'] or '?'}; "
                             f"harmful = {r['harmful'] or '?'}; solution leak = {r['solution_leak'] or '?'}; {r['notes']}")
    (run_dir / "blind_scores.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(lines))
    print(f"saved {run_dir / 'blind_scores.md'}")


def latest_run() -> Path:
    runs = sorted(p for p in (HERE / "runs").iterdir()
                  if (p / "before.json").exists() and (p / "after.json").exists())
    if not runs:
        sys.exit("no run folder with both before.json and after.json")
    return runs[-1]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["make", "score"])
    ap.add_argument("run_dir", nargs="?")
    ap.add_argument("--seed", type=int, help="fix the A/B order (default: random)")
    args = ap.parse_args()
    run_dir = Path(args.run_dir) if args.run_dir else latest_run()
    make(run_dir, args.seed) if args.cmd == "make" else score(run_dir)


if __name__ == "__main__":
    main()
