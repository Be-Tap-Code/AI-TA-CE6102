from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.models import Base

settings.database_path.parent.mkdir(parents=True, exist_ok=True)
engine = create_engine(f"sqlite:///{settings.database_path}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    # BM25 index: pre-tokenised text (CJK bigrams + folded Latin words, see
    # app/kb/tokenize.py); rowid = kb_chunks.id. Not an ORM table.
    with engine.begin() as conn:
        conn.exec_driver_sql("CREATE VIRTUAL TABLE IF NOT EXISTS kb_fts USING fts5(tokens, tokenize='unicode61')")
        # idempotent column migrations (create_all never alters an existing table)
        cols = {row[1] for row in conn.exec_driver_sql("PRAGMA table_info(chat_messages)")}
        if "web_json" not in cols:
            conn.exec_driver_sql("ALTER TABLE chat_messages ADD COLUMN web_json TEXT")
