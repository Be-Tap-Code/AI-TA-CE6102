"""Merge an interrupted eval run with a re-run of its failed items.

    python eval/merge_runs.py eval/reports/<base> eval/reports/<patch> [--judge]

Items that errored in <base> are replaced by the same item from <patch>.
Writes eval/reports/<base>-merged/{results.jsonl, summary.md}.
Run it only when no eval is running (importing run_eval resets eval/cache).
"""

import argparse
import json
from pathlib import Path

from run_eval import summarize


def load(run: Path) -> list[dict]:
    return [json.loads(l) for l in (run / "results.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("base", type=Path)
    parser.add_argument("patch", type=Path)
    parser.add_argument("--judge", action="store_true")
    args = parser.parse_args()

    patch = {r["id"]: r for r in load(args.patch) if "error" not in r}
    merged, replaced = [], []
    for r in load(args.base):
        if "error" in r and r["id"] in patch:
            merged.append(patch[r["id"]])
            replaced.append(r["id"])
        else:
            merged.append(r)
    out = args.base.with_name(args.base.name + "-merged")
    out.mkdir(exist_ok=True)
    (out / "results.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in merged) + "\n", encoding="utf-8")
    summary = summarize(merged, args.judge)
    note = f"\nMerged from `{args.base.name}` with {len(replaced)} re-run items from `{args.patch.name}`: {', '.join(replaced)}\n"
    (out / "summary.md").write_text(summary + note, encoding="utf-8")
    print(summary + note)
    print(f"report: {out}")


if __name__ == "__main__":
    main()
