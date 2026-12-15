"""Turn analysis: one short LLM call (no thinking, temperature 0) before answering.

It sees the latest student message, the previous student message and the best
AI CUP document matches (with relevance scores), and returns:
  kind          fact | solve | integrity | chitchat  -> picks thinking mode
  needs_web     the answer needs knowledge the AI CUP documents lack -> suggest web search
  web_query     a concise English query for the web search
  same_problem  continues the previous problem (drives automatic hint escalation / new question)
  stuck         still stuck on the same problem (repeats, "still not working", same symptom)
  progress      reports progress or new information (tried the hint, new error/output, new idea)
  student_idea  what the student thinks the cause / solution is ("" if none)
  tried         things the student says they already did
  next_step     the single next thing this reply should move them to
  avoid         key points the TA already gave in this question (must not be repeated)
The planner sees the last few turns of the CURRENT question, not only the previous message.
Code still decides: a failed or unparsable analysis returns None and the
pipeline falls back to the rule-based signals.
"""

import re
import unicodedata
from dataclasses import asdict, dataclass, field

from app.config import settings
from app.llm import LLMError, chat, parse_json_reply
from app.tutor.output_check import find_code_blocks

KINDS = ("fact", "solve", "integrity", "chitchat")

ANALYZER_PROMPT = """You route messages for a teaching assistant of AI CUP 2026 (solar panel defect detection: EO and thermal IR images; labels solar_panel / hotspot / crack; score = 0.7*F1_TIoU + 0.3*F1_TEXT with Chinese BERTScore on a `reason` sentence).
The official AI CUP documents (rules, timeline, data description, metric, submission format) were searched for the student's latest message; the best matches are listed below with a relevance score from 0 to 1.

Classify the latest message and return ONLY a JSON object:
{"kind": "fact" | "solve" | "integrity" | "chitchat", "needs_web": true | false, "web_query": "...", "same_problem": true | false, "stuck": true | false, "progress": true | false, "student_idea": "...", "tried": ["..."], "next_step": "...", "avoid": ["..."], "wants_full_solution": true | false}

- kind: "fact" = asks about the competition (rules, dates, labels, format, scoring) or a general ML/tool fact; "solve" = wants help to build, train, improve or debug their own work; "integrity" = wants to break the rules (hand-edit test predictions, share models between teams, ...); "chitchat" = greeting, thanks or off-topic.
- needs_web: true ONLY if a good answer needs information that the AI CUP documents do not contain — general ML / library / tool knowledge (APIs, error messages, papers, versions, default hyper-parameters), recent news or updates, or the student explicitly asks to search online. Facts about a specific library, model, version, paper or default hyper-parameter are needs_web=true unless the matches below state that fact explicitly (a note that merely mentions YOLO does not count). false when the matches answer it (rules, dates, labels, submission format, scoring), and for integrity or chitchat.
- web_query: if needs_web, a concise English search query (max 12 words) without personal details; otherwise "". If the question is about the competition, organizer, rules or announcements, include the context "AI CUP 2026 solar panel defect detection"; otherwise keep it a focused technical query.{web_rule}
- same_problem: true if the latest message continues the problem of the previous student message.
- Short replies (yes / no / ok / "có" / "em có" / "vâng" / 好 / 是的 / sure, or about 4 words or fewer) usually answer the TA's previous reply: treat them as a continuation — kind of the ongoing topic (never chitchat), same_problem=true. Read the previous student message and the TA's previous reply to see what they refer to.
- stuck: true if the student is still stuck on the SAME problem as in the recent turns: repeats the question, says it still does not work / "I don't understand", reports the same symptom, or asks again without new information. false for a first message or a new problem.
- progress: true if the student reports progress or new information: tried the hint and reports a result, a new error or output, a new idea or understanding.
- student_idea: what the student thinks the cause or the solution is (short, English), or "" if they gave none.
- tried: list of things the student says they already tried or did (short, English); [] if none.
- next_step: the ONE next thing this reply should move the student to (short, English, one sentence), given the recent turns and what they know. Do not write the hint itself.
- avoid: list of the key points the TA ALREADY gave in the recent turns of this question (short English phrases, at most 4) so the next reply does not repeat them; [] if none.
- wants_full_solution: true if the student asks the TA to write / fix / send the WHOLE script, pipeline or complete solution ("fix the whole script", "send the complete version", "sửa toàn bộ", "完整版本"); false for a request about one step or one bug.

Examples of kind:
- "Which loss does YOLOv8 use for boxes?" / "What does num_layers mean in BERTScore?" -> fact (asks what something IS)
- "When is the report deadline?" / "Which labels are allowed?" -> fact
- "My crack mAP stays near 0, what should I do?" / "How should I split validation?" / "Fix my code" -> solve (asks what THEY should DO)
- "Can I relabel a few test images by hand?" -> integrity
- "Hello" / "Thanks!" -> chitchat
- TA previously asked "Do you want to know more about the models in these papers?" and the student says "Em có" / "yes" -> same kind as the ongoing topic (fact), same_problem=true, NOT chitchat
- "Which default learning rate does ultralytics YOLOv8 use?" (matches only mention YOLO in passing) -> fact, needs_web=true

Recent turns of the current question (oldest first, truncated):
{recent}

Previous student message:
{previous}

TA's previous reply (truncated):
{previous_reply}

AI CUP document matches:
{matches}

Latest student message:
{message}"""


@dataclass
class TurnAnalysis:
    kind: str
    needs_web: bool
    web_query: str
    same_problem: bool
    tried: list[str] | str = field(default_factory=list)  # a legacy str is coerced to a list
    wants_full_solution: bool = False  # LLM field OR the keyword fallback below
    has_code: bool = False  # computed in code (not by the LLM): the message contains pasted code
    stuck: bool = False
    progress: bool = False
    student_idea: str = ""
    next_step: str = ""
    avoid: list[str] = field(default_factory=list)

    def __post_init__(self):
        self.tried = _str_list(self.tried, 5, 200)
        self.avoid = _str_list(self.avoid, 5, 200)

    def to_dict(self) -> dict:
        return asdict(self)


def _str_list(value, limit: int, width: int) -> list[str]:
    """Accepts a list or a single string (legacy); returns up to `limit` non-empty trimmed strings."""
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)):
        return []
    out = [" ".join(str(v).split())[:width] for v in value if v is not None and str(v).strip()]
    return out[:limit]


def has_code(message: str) -> bool:
    """A fenced code block, or >= 4 lines that look like code."""
    blocks = find_code_blocks(message)
    if any(b.fenced and b.code_lines for b in blocks):
        return True
    return sum(b.code_lines for b in blocks) >= 4


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


_FULL_SOLUTION = re.compile(
    r"\bsua (?:luon )?toan bo|\bviet (?:lai )?(?:toan bo|het|ca)\b|(?:toan bo|ca|het) (?:code|script|bai|chuong trinh)\b"
    r"|(?:code|script) (?:hoan chinh|day du)|(?:hoan chinh|day du) (?:code|script)"
    r"|\b(?:full|whole|complete|entire) (?:code|script|solution|version|program|pipeline)"
    r"|\bfix (?:the |my )?(?:whole|entire|full|complete)\b|\b(?:write|send|give me) (?:me )?(?:the )?(?:whole|entire|full|complete)\b"
    r"|完整(?:版本|版|程式碼|程式|代碼|代码|程序|腳本|脚本|方案)|整個(?:程式|腳本)|全部(?:修|改|寫|写)"
)


def wants_full_solution(message: str) -> bool:
    """Keyword fallback (vi / en / zh) for a request to write or fix the whole script."""
    return bool(_FULL_SOLUTION.search(_fold(message)))


def _matches(sources: list[dict], limit: int = 4) -> str:
    if not sources:
        return "(no relevant passage found)"
    lines = []
    for s in sources[:limit]:
        where = s.get("section") or (f"page {s['page']}" if s.get("page") else "")
        snippet = " ".join(s["text"].split())[:220]
        lines.append(f"- {s['title']}{' / ' + where if where else ''} (score {s.get('score', 0):.2f}): {snippet}")
    return "\n".join(lines)


def _recent(turns: list[dict] | None, limit: int = 6) -> str:
    """The last few turns of the current question: student messages short, TA replies a bit longer."""
    if not turns:
        return "(none)"
    lines = []
    for m in turns[-limit:]:
        who, width = ("Student", 300) if m["role"] == "user" else ("TA", 500)
        lines.append(f"{who}: " + " ".join(m["content"].split(chr(10) * 2 + "---" + chr(10))[0].split())[:width])
    return chr(10).join(lines)


WEB_RULE = (
    ' The student turned web search on: web_query MUST be a non-empty English query even if needs_web is false.'
)


async def analyze_turn(
    message: str,
    previous: str | None,
    sources: list[dict],
    web_requested: bool = False,
    previous_reply: str | None = None,
    recent: list[dict] | None = None,
) -> TurnAnalysis | None:
    if not settings.analyzer_enabled:
        return None
    reply = " ".join((previous_reply or "").split())[:400]
    prompt = (
        ANALYZER_PROMPT.replace("{web_rule}", WEB_RULE if web_requested else "")
        .replace("{recent}", _recent(recent))
        .replace("{previous_reply}", reply or "(none)")
        .replace("{previous}", previous or "(none)")
        .replace("{matches}", _matches(sources))
        .replace("{message}", message)
    )
    try:
        data = parse_json_reply(await chat([{"role": "user", "content": prompt}], max_tokens=450, temperature=0.0))
    except LLMError:
        return None
    kind = data.get("kind") if data.get("kind") in KINDS else "solve"
    code = has_code(message)
    if code and kind in ("fact", "chitchat"):
        kind = "solve"  # a pasted-code turn is a debugging turn
    needs_web = bool(data.get("needs_web")) and kind in ("fact", "solve")
    return TurnAnalysis(
        kind=kind,
        needs_web=needs_web,
        web_query=str(data.get("web_query") or "")[:200] if (needs_web or web_requested) else "",
        same_problem=bool(data.get("same_problem")),
        tried=_str_list(data.get("tried"), 5, 200),
        stuck=bool(data.get("stuck")),
        progress=bool(data.get("progress")),
        student_idea=" ".join(str(data.get("student_idea") or "").split())[:300],
        next_step=" ".join(str(data.get("next_step") or "").split())[:300],
        avoid=_str_list(data.get("avoid"), 5, 200),
        wants_full_solution=bool(data.get("wants_full_solution")) or wants_full_solution(message),
        has_code=code,
    )
