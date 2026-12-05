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


def check_reply(reply: str, tier: int) -> CheckResult:
    limit = min(TIER_CODE_LIMITS.get(tier, settings.max_code_lines), settings.max_code_lines)
    blocks = find_code_blocks(reply)
    total = sum(b.code_lines for b in blocks)
    definition = any(has_definition("\n".join(b.lines)) for b in blocks)
    reasons = []
    if total > limit:
        reasons.append(f"too_much_code:{total}>{limit}")
    if definition:
        reasons.append("complete_definition")
    return CheckResult(not reasons, tier, limit, total, definition, reasons)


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


def redo_instruction(result: CheckResult) -> str:
    """Extra system message for the regeneration call."""
    problems = []
    if result.code_lines > result.limit:
        problems.append(
            f"it contained {result.code_lines} lines of code, but at this hint level at most {result.limit} "
            + ("lines are allowed" if result.limit else "lines are allowed (no code block at all)")
        )
    if result.has_definition:
        problems.append("it contained a complete function or class definition")
    return (
        "Your previous draft was blocked by the output check because " + " and ".join(problems) + ". "
        "Rewrite it as a hint for the student: explain the idea and the next step in words, ask a guiding "
        "question, and do not write a complete function or class. "
        + (f"If you show code, keep it to at most {result.limit} short lines with TODOs." if result.limit else "Do not include any code block.")
    )
