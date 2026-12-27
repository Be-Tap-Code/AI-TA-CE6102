"""Show every reply the student never saw: drafts blocked by the output check or replaced by the critic.

    python scripts/show_blocked.py                 # from backend/, all threads
    python scripts/show_blocked.py --thread 3      # one thread
    python scripts/show_blocked.py --full          # whole drafts instead of the first 300 characters

Reads the hash-chained turn log (data/logs/turns.jsonl). Idea from the AI TA of 又萱 (show_blocked.py).
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.tutor import logger  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--thread", type=int, default=None)
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()

    total = 0
    for rec in logger.read_records(args.thread):
        blocked = rec.get("blocked_attempts") or []
        if rec.get("role") != "assistant" or not blocked:
            continue
        print(f"=== thread {rec['thread_id']} · question {rec.get('question_no')} · tier {rec.get('tier')} "
              f"· {rec.get('stage')} · {rec.get('time', '')}")
        for b in blocked:
            total += 1
            why = b.get("reasons") if b["blocked_by"] == "output_check" else {
                k: v for k, v in (b.get("issues") or {}).items() if v and k != "verdict"}
            draft = b["draft"] if args.full else b["draft"][:300] + ("…" if len(b["draft"]) > 300 else "")
            print(f"--- attempt {b['attempt']} blocked by {b['blocked_by']}: {why}")
            print(draft)
        print(f"+++ shown to the student:\n{rec['content'][:300]}\n")
    print(f"{total} blocked draft(s)")


if __name__ == "__main__":
    main()
