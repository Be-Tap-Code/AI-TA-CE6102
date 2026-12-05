"""Index the knowledge base: BM25 always, embeddings when the embed server is up.

    python scripts/ingest_kb.py            # from backend/
    python scripts/ingest_kb.py --no-embed
"""

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db import SessionLocal, init_db  # noqa: E402
from app.kb.ingest import EmbedError, embed_pending, ingest  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-embed", action="store_true")
    args = parser.parse_args()
    init_db()
    with SessionLocal() as db:
        print("ingest:", ingest(db))
        if not args.no_embed:
            try:
                print("embed:", asyncio.run(embed_pending(db)))
            except EmbedError as exc:
                print(f"embed skipped: {exc} (BM25 index is ready; rerun when the embed server is up)")


if __name__ == "__main__":
    main()
