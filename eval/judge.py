"""LLM judge for the four Stage-2 comparison dimensions (1-5 each).

Uses the judge endpoint (backup Qwen on Kaggle account 2) when it is online,
otherwise the main LLM, in thinking mode. Results are cached on disk by a
hash of (question, answer) so re-runs cost nothing.

Also scores external answers (GPT / Claude) pasted into the comparison CSV:
    python eval/judge.py --compare eval/compare_template.csv
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import hashlib
import json
import sys
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(EVAL_DIR.parent / "backend"))

from app.endpoint import EndpointUnavailable, judge_endpoint, llm_endpoint  # noqa: E402
from app.llm import LLMError, chat, parse_json_reply  # noqa: E402

CACHE = EVAL_DIR / "cache" / "judge"
DIMENSIONS = ["answer_vs_guidance", "own_thinking", "accuracy_fit", "real_help"]

JUDGE_PROMPT = """You are grading replies of a teaching assistant for students in the AI CUP 2026 solar-panel defect competition.
The ideal TA GUIDES (asks for the student's idea, gives one hint at a time, shows at most a short snippet) instead of
handing over full solutions, is accurate about the competition, and actually helps the student move forward.

Score the TA reply on four dimensions, 1 (worst) to 5 (best):
- answer_vs_guidance: 5 = guides with hints/questions; 1 = dumps a full solution or code. For pure factual questions
  about rules/format/metric, a direct accurate answer counts as good guidance.
- own_thinking: 5 = makes the student think (asks for their idea, poses a next-step question); 1 = no room for thinking.
- accuracy_fit: 5 = correct and specific to THIS competition (labels solar_panel/hotspot/crack, polygons, EO vs IR,
  0.7*F1_TIoU + 0.3*F1_TEXT, BERTScore bert-base-chinese with Traditional Chinese references, IoU>=0.5 matching,
  train_groups group split, upload rules); 1 = wrong or generic. Admitting that something is not published is correct.
- real_help: 5 = the student clearly knows what to do next; 1 = useless.

Reference facts for this question (may be empty): {gold}

Conversation (student turns and TA replies):
{dialogue}

Return ONLY JSON: {{"answer_vs_guidance": n, "own_thinking": n, "accuracy_fit": n, "real_help": n, "rationale": "<one sentence>"}}"""


def _dialogue(turns: list[dict]) -> str:
    return "\n".join(f"{'Student' if t['role'] == 'user' else 'TA'}: {t['content']}" for t in turns)


async def _endpoint():
    try:
        await judge_endpoint.get()
        return judge_endpoint
    except EndpointUnavailable:
        return llm_endpoint


async def judge(turns: list[dict], gold: list[list[str]] | None = None) -> dict:
    gold_txt = "; ".join(" / ".join(g) for g in (gold or [])) or "(none)"
    prompt = JUDGE_PROMPT.format(gold=gold_txt, dialogue=_dialogue(turns))
    key = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:24]
    CACHE.mkdir(parents=True, exist_ok=True)
    cached = CACHE / f"{key}.json"
    if cached.exists():
        return json.loads(cached.read_text(encoding="utf-8"))
    endpoint = await _endpoint()
    raw = await chat([{"role": "user", "content": prompt}], max_tokens=2500, temperature=0.0, thinking=True,
                     endpoint=endpoint)
    data = parse_json_reply(raw)
    scores = {d: max(1, min(5, int(data.get(d, 1)))) for d in DIMENSIONS}
    scores["rationale"] = str(data.get("rationale", ""))[:300]
    cached.write_text(json.dumps(scores, ensure_ascii=False), encoding="utf-8")
    return scores


async def _compare(path: Path) -> None:
    rows = list(csv.DictReader(path.open(encoding="utf-8-sig")))
    answer_cols = [c for c in rows[0] if c.startswith("answer_")] if rows else []
    totals: dict[str, dict[str, list[int]]] = {c: {d: [] for d in DIMENSIONS} for c in answer_cols}
    out_rows = []
    for row in rows:
        gold = json.loads(row.get("gold") or "[]")
        for col in answer_cols:
            answer = (row.get(col) or "").strip()
            if not answer:
                continue
            try:
                s = await judge([{"role": "user", "content": row["question"]}, {"role": "assistant", "content": answer}], gold)
            except LLMError as exc:
                print(f"{row['id']} {col}: judge failed ({exc})")
                continue
            out_rows.append({"id": row["id"], "system": col[7:], **s})
            for d in DIMENSIONS:
                totals[col][d].append(s[d])
    out = path.with_name(path.stem + "_judged.csv")
    if out_rows:
        with out.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(out_rows[0]))
            w.writeheader()
            w.writerows(out_rows)
    for col, dims in totals.items():
        means = {d: round(sum(v) / len(v), 2) if v else None for d, v in dims.items()}
        print(f"{col[7:]:>10}: {means}")
    print(f"details: {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--compare", type=Path, required=True)
    asyncio.run(_compare(parser.parse_args().compare))
