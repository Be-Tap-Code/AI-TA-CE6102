"""Output check: runs in code after Qwen answers, before the student sees it.

Basic rule (course rubric): a reply fails if it has more than 10 lines of
code, or contains a complete function or class definition. The limit is
stricter on lower tiers (tier 1 = direction only, no code block).

Code is counted from fenced blocks (``` / ~~~) plus unfenced runs of lines
that look like code (models sometimes forget the fences). Blank lines and
comment-only lines are not counted. Inline `code` is never counted.
"""

import ast
import re
from dataclasses import asdict, dataclass, field

from app.config import settings

TIER_CODE_LIMITS = {1: 0, 2: 3, 3: 10}

_FENCE_RE = re.compile(r"^(\s*)(```|~~~)(.*)$")
_COMMENT_RE = re.compile(r"^\s*(#|//|--|/\*|\*|\*/)")
# Definitions in languages a student is likely to see (Python first).
_DEF_RE = re.compile(
    r"^\s*(async\s+def|def)\s+\w+\s*\(.*\)\s*(->[^:]*)?:\s*$"
    r"|^\s*class\s+\w+\s*(\([^)]*\))?\s*:\s*$"
    r"|^\s*(export\s+)?(async\s+)?function\s+\w+\s*\(.*\)\s*\{"
    r"|^\s*(public|private|protected|static|\s)*[\w<>\[\]]+\s+\w+\s*\([^;]*\)\s*\{\s*$"
)
# Heuristic for unfenced code lines.
_CODE_LINE_RE = re.compile(
    r"^\s*(import\s+\w|from\s+[\w.]+\s+import\s|def\s+\w+\(|class\s+\w+|for\s+.+\s+in\s+.+:\s*$|while\s+.+:\s*$"
    r"|if\s+.+:\s*$|elif\s+.+:\s*$|else:\s*$|try:\s*$|except.*:\s*$|with\s+.+:\s*$|return\b|print\("
    r"|[A-Za-z_][\w.\[\]'\"]*\s*(=|\+=|-=)\s*\S.*$|[A-Za-z_][\w.]*\(.*\)\s*$|!pip\s|pip install\s)"
)


@dataclass
class CodeBlock:
    lines: list[str]
    fenced: bool
    start: int  # line index in the reply
    end: int  # exclusive

    @property
    def code_lines(self) -> int:
        return sum(1 for ln in self.lines if ln.strip() and not _COMMENT_RE.match(ln))


@dataclass
class CheckResult:
    passed: bool
    tier: int
    limit: int
    code_lines: int
    has_definition: bool
    reasons: list[str] = field(default_factory=list)
    repeats_previous: bool = False
    missing_example: bool = False
    web_uncited: bool = False
    mixed_language: bool = False

    @property
    def code_problem(self) -> bool:
        """True when the reply breaks the code rule (as opposed to a pedagogy-only problem)."""
        return self.code_lines > self.limit or self.has_definition

    def to_dict(self) -> dict:
        return asdict(self)


def find_code_blocks(reply: str) -> list[CodeBlock]:
    lines = reply.splitlines()
    blocks: list[CodeBlock] = []
    i = 0
    while i < len(lines):
        fence = _FENCE_RE.match(lines[i])
        if fence:
            marker = fence.group(2)
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith(marker):
                j += 1
            blocks.append(CodeBlock(lines[i + 1 : j], True, i, min(j + 1, len(lines))))
            i = j + 1
            continue
        # unfenced run: >= 2 consecutive code-looking (or indented continuation) lines
        if _CODE_LINE_RE.match(lines[i]):
            j = i + 1
            while j < len(lines) and lines[j].strip() and (
                _CODE_LINE_RE.match(lines[j]) or lines[j].startswith(("    ", "\t"))
            ):
                j += 1
            if j - i >= 2:
                blocks.append(CodeBlock(lines[i:j], False, i, j))
                i = j
                continue
        i += 1
    return blocks


def has_definition(code: str) -> bool:
    """A complete function/class = a def/class header followed by a body."""
    try:
        tree = ast.parse(code)
        if any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) for n in ast.walk(tree)):
            return True
    except (SyntaxError, ValueError):
        pass
    lines = code.splitlines()
    for idx, line in enumerate(lines):
        if _DEF_RE.match(line):
            body = [ln for ln in lines[idx + 1 :] if ln.strip()]
            if body and (len(body[0]) - len(body[0].lstrip()) > len(line) - len(line.lstrip()) or "{" in line):
                return True
    return False


_SHINGLE_DROP = re.compile(r"[\W_]+")
REPEAT_THRESHOLD = 0.6


def similarity(a: str, b: str, n: int = 5) -> float:
    """Jaccard similarity of character 5-gram shingles (language independent)."""
    sa, sb = (_SHINGLE_DROP.sub("", t.lower()) for t in (a, b))
    ga = {sa[i : i + n] for i in range(max(1, len(sa) - n + 1))}
    gb = {sb[i : i + n] for i in range(max(1, len(sb) - n + 1))}
    return len(ga & gb) / max(1, len(ga | gb))


def check_reply(
    reply: str, tier: int, *, previous: str | None = None, require_example: bool = False,
    require_web_cite: bool = False, lang: str | None = None,
) -> CheckResult:
    """previous: the TA's last reply to the same question (a "More hints" reply must add something new).
    require_example: tier 3 reached through "More hints" must show a short code example.
    lang: for vi/en replies, stray Chinese words in the prose (Qwen code-switching) are flagged."""
    limit = min(TIER_CODE_LIMITS.get(tier, settings.max_code_lines), settings.max_code_lines)
    blocks = find_code_blocks(reply)
    total = sum(b.code_lines for b in blocks)
    definition = any(has_definition("\n".join(b.lines)) for b in blocks)
    reasons = []
    if total > limit:
        reasons.append(f"too_much_code:{total}>{limit}")
    if definition:
        reasons.append("complete_definition")
    repeats = bool(previous) and similarity(reply, previous) >= REPEAT_THRESHOLD
    if repeats:
        reasons.append("repeats_previous")
    missing = require_example and tier == 3 and total == 0
    if missing:
        reasons.append("tier3_missing_example")
    uncited = require_web_cite and not re.search(r"\[W\d+\]", reply)
    if uncited:
        reasons.append("web_uncited")
    mixed = lang in ("vi", "en") and has_stray_chinese(reply)
    if mixed:
        reasons.append("mixed_language")
    return CheckResult(not reasons, tier, limit, total, definition, reasons, repeats, missing, uncited, mixed)


# Chinese is legitimate inside code, `inline code` and quotes (e.g. an example `reason` sentence).
_QUOTED = re.compile(r"```.*?```|`[^`\n]*`|\"[^\"\n]*\"|“[^”\n]*”|「[^」\n]*」|『[^』\n]*』", re.S)
_HAN = re.compile(r"[㐀-鿿]")


def has_stray_chinese(reply: str) -> bool:
    return bool(_HAN.search(_QUOTED.sub(" ", reply)))


_REMOVED_NOTE = {
    "vi": "_(Đoạn code mẫu đã được ẩn — hãy thử tự viết bước này, hoặc bấm **Thêm gợi ý**.)_",
    "en": "_(Code example hidden — try writing this step yourself, or press **More hints**.)_",
    "zh-TW": "_（範例程式碼已隱藏——請先試著自己寫這一步，或按 **更多提示**。）_",
}


def strip_code(reply: str, lang: str) -> str:
    """Last-resort fallback after the retries: remove every code block."""
    lines = reply.splitlines()
    for block in sorted(find_code_blocks(reply), key=lambda b: b.start, reverse=True):
        lines[block.start : block.end] = [_REMOVED_NOTE.get(lang, _REMOVED_NOTE["en"])]
    return "\n".join(lines).strip()


_REPLY_LANG = {"vi": "Vietnamese (Tiếng Việt)", "en": "English"}


def redo_instruction(result: CheckResult, lang: str | None = None) -> str:
    """Extra system message for the regeneration call."""
    problems = []
    if result.code_lines > result.limit:
        problems.append(
            f"it contained {result.code_lines} lines of code, but at this hint level at most {result.limit} "
            + ("lines are allowed" if result.limit else "lines are allowed (no code block at all)")
        )
    if result.has_definition:
        problems.append("it contained a complete function or class definition")
    if result.repeats_previous:
        problems.append("it repeated your previous reply instead of going one level deeper")
    if result.missing_example:
        problems.append("at tier 3 it must include a short code example but had none")
    if result.web_uncited:
        problems.append("web results were provided but the reply cites none of them")
    if result.mixed_language:
        problems.append("it slipped Chinese words into the text")
    text = "Your previous draft was blocked by the output check because " + " and ".join(problems) + ". "
    if result.code_problem:
        return text + (
            "Rewrite it as a hint for the student: explain the idea and the next step in words, ask a guiding "
            "question, and do not write a complete function or class. "
            + (f"If you show code, keep it to at most {result.limit} short lines with TODOs." if result.limit else "Do not include any code block.")
        )
    text += "Rewrite it: keep it short, add the NEW next step for the student, and end with a guiding question."
    if result.web_uncited:
        text += (" Put [W#] right after every statement that comes from the external web results and say "
                 "once that this part comes from an external source the student should verify; if you did not "
                 "use them, say so in one short sentence.")
    if result.mixed_language:
        name = _REPLY_LANG.get(lang or "", "the student's language")
        text += (f" Rewrite the WHOLE reply in {name}, with no Chinese words in the prose; Chinese is allowed only "
                 "inside quotes or `code` (e.g. an example reason sentence).")
    if result.missing_example:
        text += f" Include one ```python block of 3-{result.limit} lines showing that step, with TODOs."
    return text
