"""Verify the hash chain of the conversation log (detects edited/removed lines).

    python scripts/verify_log.py [path/to/turns.jsonl]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.tutor.logger import verify  # noqa: E402

if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    ok, n, msg = verify(path)
    print(f"{'OK' if ok else 'TAMPERED'}: {n} records verified — {msg}")
    sys.exit(0 if ok else 1)
