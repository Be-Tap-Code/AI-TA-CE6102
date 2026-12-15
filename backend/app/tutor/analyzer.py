"""Turn analysis: one short LLM call (no thinking, temperature 0) before answering.

It sees the latest student message, the previous student message and the best
AI CUP document matches (with relevance scores), and returns:
  kind          fact | solve | integrity | chitchat  -> picks thinking mode
  needs_web     the answer needs knowledge the AI CUP documents lack -> suggest web search
  web_query     a concise English query for the web search
  same_problem  continues the previous problem (logged; groundwork for automatic hint escalation)
  tried         what the student says they already tried (logged)
Code still decides: a failed or unparsable analysis returns None and the
pipeline falls back to the rule-based signals.
"""

from dataclasses import asdict, dataclass

from app.config import settings
from app.llm import LLMError, chat, parse_json_reply
from app.tutor.output_check import find_code_blocks

KINDS = ("fact", "solve", "integrity", "chitchat")

ANALYZER_PROMPT = """You route messages for a teaching assistant of AI CUP 2026 (solar panel defect detection: EO and thermal IR images; labels solar_panel / hotspot / crack; score = 0.7*F1_TIoU + 0.3*F1_TEXT with Chinese BERTScore on a `reason` sentence).
The official AI CUP documents (rules, timeline, data description, metric, submission format) were searched for the student's latest message; the best matches are listed below with a relevance score from 0 to 1.

Classify the latest message and return ONLY a JSON object:
{"kind": "fact" | "solve" | "integrity" | "chitchat", "needs_web": true | false, "web_query": "...", "same_problem": true | false, "tried": "..."}

- kind: "fact" = asks about the competition (rules, dates, labels, format, scoring) or a general ML/tool fact; "solve" = wants help to build, train, improve or debug their own work; "integrity" = wants to break the rules (hand-edit test predictions, share models between teams, ...); "chitchat" = greeting, thanks or off-topic.
- needs_web: true ONLY if a good answer needs information that the AI CUP documents do not contain — general ML / library / tool knowledge (APIs, error messages, papers, versions, default hyper-parameters), recent news or updates, or the student explicitly asks to search online. Facts about a specific library, model, version, paper or default hyper-parameter are needs_web=true unless the matches below state that fact explicitly (a note that merely mentions YOLO does not count). false when the matches answer it (rules, dates, labels, submission format, scoring), and for integrity or chitchat.
- web_query: if needs_web, a concise English search query (max 12 words) without personal details; otherwise "". If the question is about the competition, organizer, rules or announcements, include the context "AI CUP 2026 solar panel defect detection"; otherwise keep it a focused technical query.{web_rule}
- same_problem: true if the latest message continues the problem of the previous student message.
- Short replies (yes / no / ok / "có" / "em có" / "vâng" / 好 / 是的 / sure, or about 4 words or fewer) usually answer the TA's previous reply: treat them as a continuation — kind of the ongoing topic (never chitchat), same_problem=true. Read the previous student message and the TA's previous reply to see what they refer to.
- tried: what the student says they have already tried or observed (short, in English), or "".

Examples of kind:
- "Which loss does YOLOv8 use for boxes?" / "What does num_layers mean in BERTScore?" -> fact (asks what something IS)
- "When is the report deadline?" / "Which labels are allowed?" -> fact
- "My crack mAP stays near 0, what should I do?" / "How should I split validation?" / "Fix my code" -> solve (asks what THEY should DO)
- "Can I relabel a few test images by hand?" -> integrity
- "Hello" / "Thanks!" -> chitchat
- TA previously asked "Do you want to know more about the models in these papers?" and the student says "Em có" / "yes" -> same kind as the ongoing topic (fact), same_problem=true, NOT chitchat
- "Which default learning rate does ultralytics YOLOv8 use?" (matches only mention YOLO in passing) -> fact, needs_web=true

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
    tried: str
    has_code: bool = False  # computed in code (not by the LLM): the message contains pasted code

    def to_dict(self) -> dict:
        return asdict(self)


def has_code(message: str) -> bool:
    """A fenced code block, or >= 4 lines that look like code."""
    blocks = find_code_blocks(message)
    if any(b.fenced and b.code_lines for b in blocks):
        return True
    return sum(b.code_lines for b in blocks) >= 4


def _matches(sources: list[dict], limit: int = 4) -> str:
    if not sources:
        return "(no relevant passage found)"
    lines = []
    for s in sources[:limit]:
        where = s.get("section") or (f"page {s['page']}" if s.get("page") else "")
        snippet = " ".join(s["text"].split())[:220]
        lines.append(f"- {s['title']}{' / ' + where if where else ''} (score {s.get('score', 0):.2f}): {snippet}")
    return "\n".join(lines)


WEB_RULE = (
    ' The student turned web search on: web_query MUST be a non-empty English query even if needs_web is false.'
)


async def analyze_turn(
    message: str,
    previous: str | None,
    sources: list[dict],
    web_requested: bool = False,
    previous_reply: str | None = None,
) -> TurnAnalysis | None:
    if not settings.analyzer_enabled:
        return None
    reply = " ".join((previous_reply or "").split())[:400]
    prompt = (
        ANALYZER_PROMPT.replace("{web_rule}", WEB_RULE if web_requested else "")
        .replace("{previous_reply}", reply or "(none)")
        .replace("{previous}", previous or "(none)")
        .replace("{matches}", _matches(sources))
        .replace("{message}", message)
    )
    try:
        data = parse_json_reply(await chat([{"role": "user", "content": prompt}], max_tokens=200, temperature=0.0))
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
        tried=str(data.get("tried") or "")[:300],
        has_code=code,
    )
