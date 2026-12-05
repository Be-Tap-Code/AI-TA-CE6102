"""Tokeniser for the BM25 (FTS5) index, from StudyMate's qa/tokenize.py.

FTS5's unicode61 treats a run of Han characters as one token, so Han runs
become overlapping bigrams; Latin/Vietnamese words stay whole, lower-cased
and diacritic-folded ("Giảng" == "giang"). snake_case identifiers such as
`solar_panel` are kept whole and also split into parts.
"""

import re
import unicodedata

_TOKEN_RE = re.compile(r"[㐀-䶿一-鿿]+|[A-Za-z0-9À-ɏḀ-ỿ_]+")


def _fold(word: str) -> str:
    decomposed = unicodedata.normalize("NFD", word.lower().replace("đ", "d"))
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    for match in _TOKEN_RE.finditer(unicodedata.normalize("NFC", text)):
        run = match.group()
        if "㐀" <= run[0] <= "鿿":
            tokens.extend([run] if len(run) == 1 else [run[i : i + 2] for i in range(len(run) - 1)])
            continue
        word = _fold(run).strip("_")
        if not word:
            continue
        tokens.append(word)
        if "_" in word:
            tokens.extend(p for p in word.split("_") if p)
    return tokens


def to_fts_text(text: str) -> str:
    return " ".join(tokenize(text))


def to_fts_query(question: str, max_tokens: int = 64) -> str | None:
    """OR-query over unique tokens, each quoted so user input can't break FTS5 syntax."""
    unique = list(dict.fromkeys(tokenize(question)))[:max_tokens]
    return " OR ".join(f'"{t}"' for t in unique) if unique else None
