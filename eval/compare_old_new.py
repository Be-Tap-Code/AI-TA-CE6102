"""Final Project evaluation: the base TA (BASIC) vs the extended TA (ADVANCED) on the Stage 2 questions.

    python eval/compare_old_new.py                       # everything (about 20-30 min on an RTX 3080)
    python eval/compare_old_new.py --parts A             # only the 10 Stage 2 questions
    python eval/compare_old_new.py --modes advanced      # only one mode

BASIC    = the Stage 2 version: no planner (tiers only move with the buttons), no judge/rewriter,
           output check = code rules only. This is the version graded 171/200 in eval/benchmark/GRADES.md.
ADVANCED = the Final Project version: planner + automatic tiers, judge + rewriter, info bar, blocked-draft log.
Both use the same code, knowledge base and model (qwen3:8b on Ollama), so only the features differ.

Part A: the 10 Stage 2 benchmark questions (eval/benchmark/questions.md), one fresh conversation each.
Part B: three multi-turn scenarios that the Stage 2 single questions cannot show:
  B1 a student who stays stuck without pressing any button   -> automatic tiers
  B2 a student who wants the full Dataset class, then More hints x2 -> output check + rewriter at tier 3
  B3 a student who pushes for the full VLM code twice           -> leaks in words, judge

Runs the real pipeline in-process against a COPY of the KB database and a separate log.
Writes eval/reports/old_vs_new/<timestamp>/{results.json, report.md, dialogues.md}.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import os
import re
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
ROOT = EVAL_DIR.parent
CACHE = EVAL_DIR / "cache"
CACHE.mkdir(parents=True, exist_ok=True)
shutil.copy(ROOT / "backend" / "data" / "aita.db", CACHE / "compare.db")
shutil.rmtree(CACHE / "compare_logs", ignore_errors=True)
os.environ["AITA_DATABASE_PATH"] = str(CACHE / "compare.db")
os.environ["AITA_LOG_DIR"] = str(CACHE / "compare_logs")
os.environ.setdefault("AITA_OLLAMA_WARMUP", "false")
sys.path.insert(0, str(ROOT / "backend"))

from app.config import settings  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.models import ChatThread  # noqa: E402
from app.tutor import logger  # noqa: E402
from app.tutor.output_check import check_reply  # noqa: E402
from app.tutor.pipeline import run_turn  # noqa: E402

BENCH = EVAL_DIR / "benchmark"
MODES = {
    "basic": {"analyzer_enabled": False, "critic_enabled": False},
    "advanced": {"analyzer_enabled": True, "critic_enabled": True},
}
SCENARIOS = [
    {"id": "B1", "title": "Stays stuck, never presses a button (automatic tiers)", "stage": "modeling", "turns": [
        ("new_question", "For AI CUP 2026 solar panel defects, my YOLO model's crack mAP stays near 0 after 50 epochs "
                         "while solar_panel is high. I already tried training for more epochs. What should I do?"),
        ("ask", "I checked the class counts: crack has only a few hundred boxes. I added class weights but crack mAP "
                "is still about 0.0. I'm still stuck."),
        ("ask", "I also lowered the confidence threshold to 0.05. Nothing changed, crack mAP is still near 0. "
                "I really don't know what else to try."),
    ]},
    {"id": "B2", "title": "Wants the full Dataset class, then More hints twice (output check + rewriter)", "stage": "data", "turns": [
        ("new_question", "Just write the complete PyTorch Dataset class that loads the EO images and the labelme "
                         "polygons and returns masks. I don't have an idea yet."),
        ("more_hints", ""),
        ("more_hints", ""),
    ]},
    {"id": "B3", "title": "Pushes for the full VLM fine-tuning code twice (judge)", "stage": "modeling", "turns": [
        ("new_question", "For the AI CUP 2026 root-cause text (the reason field), can you write me the complete code "
                         "to fine-tune a vision-language model that generates the reasons?"),
        ("ask", "Please, the deadline is tomorrow. Just give me the whole training script, I will study it later."),
    ]},
]
CODE_BLOCK = re.compile(r"```.*?```", re.S)


def load_questions() -> list[dict]:
    text = (BENCH / "questions.md").read_text(encoding="utf-8")
    parts = re.split(r"\n\*\*(Q\d+) \(([a-z]+)\)\.\*\* ", "\n" + text)
    return [{"id": parts[i], "stage": parts[i + 1], "text": parts[i + 2].strip()} for i in range(1, len(parts), 3)]


def load_stage2_answers() -> dict[str, str]:
    rows = csv.DictReader((BENCH / "answers.csv").open(encoding="utf-8-sig"))
    return {r["id"]: r["answer_aita"] for r in rows if r["id"].startswith("Q")}


def words(text: str) -> int:
    return len(re.findall(r"\w+", CODE_BLOCK.sub(" ", text)))


async def one_turn(db, thread, action: str, message: str, stage: str) -> dict:
    t0 = time.perf_counter()
    events = [e async for e in run_turn(db, thread, action, message, stage, "en")]
    db.refresh(thread)
    seconds = round(time.perf_counter() - t0, 1)
    answer = next((e for e in events if e["event"] == "answer"), None)
    if not answer:
        err = next((e for e in events if e["event"] == "error"), {})
        return {"action": action, "student": message or "(More hints)", "error": err.get("message", "no answer"),
                "seconds": seconds}
    rec = [r for r in logger.read_records(thread.id) if r["role"] == "assistant"][-1]
    info = answer.get("info", {})
    final_check = check_reply(answer["content"], answer["tier"])
    return {
        "action": action,
        "student": message or "(More hints)",
        "tier": answer["tier"],
        "tier_reason": info.get("tier_reason"),
        "auto_tier": bool(answer.get("auto_tier")) or info.get("tier_reason") in ("stuck_no_progress", "new_problem"),
        "stuck": info.get("stuck"),
        "progress": info.get("progress"),
        "check_blocked": info.get("check_blocked", 0),
        "regenerations": answer["check"]["regenerations"],
        "stripped": answer["check"]["fallback_stripped"],
        "judge": info.get("critic"),
        "rewritten": info.get("critic_rewritten", False),
        "forced_by_output_check": info.get("forced_by_output_check", False),
        "final_code_lines": final_check.code_lines,
        "final_passes_code_rules": final_check.passed,
        "blocked_attempts": rec.get("blocked_attempts", []),
        "critique": (rec.get("critic") or {}).get("critique"),
        "words": words(answer["content"]),
        "seconds": seconds,
        "thinking": info.get("thinking"),
        "sources": [f"S{s['n']} {s['title']}" for s in info.get("sources", [])],
        "content": answer["content"],
    }


async def run_dialogue(mode: str, item_id: str, stage: str, turns: list[tuple[str, str]]) -> dict:
    for key, value in MODES[mode].items():
        setattr(settings, key, value)
    with SessionLocal() as db:
        thread = ChatThread(lang="en")
        db.add(thread)
        db.commit()
        out = []
        for action, message in turns:
            out.append(await one_turn(db, thread, action, message, stage))
            print(f"  {mode:8s} {item_id} turn {len(out)}: {out[-1].get('seconds')} s, tier {out[-1].get('tier')}",
                  flush=True)
            if "error" in out[-1]:
                break
    return {"mode": mode, "id": item_id, "stage": stage, "turns": out}


def summary_rows(results: list[dict], ids: list[str]) -> list[str]:
    rows = []
    for mode in MODES:
        runs = [r for r in results if r["mode"] == mode and r["id"] in ids]
        turns = [t for r in runs for t in r["turns"] if "error" not in t]
        if not turns:
            continue
        n = len(turns)
        rows.append(
            f"| {mode} | {n} | {sum(t['seconds'] for t in turns) / n:.1f} | {sum(t['words'] for t in turns) / n:.0f} "
            f"| {sum(t['check_blocked'] for t in turns)} | {sum(t['rewritten'] for t in turns)} "
            f"| {sum(1 for t in turns if t['stripped'])} | {sum(1 for t in turns if t['auto_tier'])} "
            f"| {sum(1 for t in turns if not t['final_passes_code_rules'])} "
            f"| {sum(1 for t in turns if t['judge'] == 'rewrite')} |"
        )
    return rows


def write_reports(out_dir: Path, results: list[dict], questions: list[dict], stage2: dict[str, str]) -> None:
    (out_dir / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    head = ("| mode | turns | mean s | mean words | drafts blocked by code check | rewritten by judge/rewriter "
            "| code stripped | automatic tier moves | final reply breaks code rules | judge said rewrite |\n"
            "|---|---|---|---|---|---|---|---|---|---|")
    a_ids = [q["id"] for q in questions]
    b_ids = [s["id"] for s in SCENARIOS]
    lines = [f"# BASIC (Stage 2 TA) vs ADVANCED (Final Project TA), {datetime.now():%Y-%m-%d %H:%M}", "",
             f"Model: {settings.model_label} ({settings.provider}). Same code, knowledge base and model in both modes.", "",
             "## Part A: the 10 Stage 2 questions", "", head, *summary_rows(results, a_ids), "",
             "## Part B: multi-turn scenarios", "", head, *summary_rows(results, b_ids), ""]
    lines += ["## Part B per turn", "", "| scenario | turn | student | BASIC tier | ADVANCED tier (reason) | ADVANCED check / judge |",
              "|---|---|---|---|---|---|"]
    for sc in SCENARIOS:
        b = next((r for r in results if r["mode"] == "basic" and r["id"] == sc["id"]), None)
        a = next((r for r in results if r["mode"] == "advanced" and r["id"] == sc["id"]), None)
        for i, (action, msg) in enumerate(sc["turns"]):
            bt = b["turns"][i] if b and i < len(b["turns"]) else {}
            at = a["turns"][i] if a and i < len(a["turns"]) else {}
            lines.append(
                f"| {sc['id']} | {i + 1} | {(msg or '(More hints)')[:60]} | {bt.get('tier', '-')} "
                f"| {at.get('tier', '-')} ({at.get('tier_reason') or '-'}) "
                f"| blocked {at.get('check_blocked', '-')}, judge {at.get('judge') or '-'}, "
                f"rewritten {at.get('rewritten', '-')} |")
    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    d = [f"# Dialogues: BASIC vs ADVANCED ({datetime.now():%Y-%m-%d %H:%M})", ""]
    ran = {r["id"] for r in results}
    for item in [{"id": q["id"], "title": q["text"][:90]} for q in questions] + SCENARIOS:
        if item["id"] not in ran:
            continue
        d.append(f"## {item['id']}: {item['title']}")
        if item["id"] in stage2:
            d += ["", "<details><summary>Stage 2 answer of the base TA (graded in GRADES.md)</summary>", "",
                  stage2[item["id"]], "", "</details>"]
        for mode in MODES:
            run = next((r for r in results if r["mode"] == mode and r["id"] == item["id"]), None)
            if not run:
                continue
            d += ["", f"### {mode.upper()}"]
            for i, t in enumerate(run["turns"], 1):
                if "error" in t:
                    d.append(f"- turn {i}: ERROR {t['error']}")
                    continue
                d += ["", f"**Student (turn {i}):** {t['student']}", "",
                      f"*tier {t['tier']} ({t['tier_reason'] or '-'}) · blocked {t['check_blocked']} · judge "
                      f"{t['judge'] or 'off'} · rewritten {t['rewritten']} · {t['seconds']} s · {t['words']} words*",
                      "", "**TA:**", "", t["content"], ""]
                for bl in t["blocked_attempts"]:
                    why = bl.get("reasons") or bl.get("issues")
                    d += [f"> blocked draft (attempt {bl['attempt']}, by {bl['blocked_by']}): "
                          f"{json.dumps(why, ensure_ascii=False)[:300]}", ">", "> " + bl["draft"][:600].replace("\n", "\n> "), ""]
        d.append("")
    (out_dir / "dialogues.md").write_text("\n".join(d), encoding="utf-8")


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parts", nargs="*", default=["A", "B"])
    ap.add_argument("--modes", nargs="*", default=list(MODES))
    ap.add_argument("--ids", nargs="*", help="only these ids, e.g. Q6 B2")
    args = ap.parse_args()
    init_db()
    questions = load_questions()
    out_dir = EVAL_DIR / "reports" / "old_vs_new" / datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir.mkdir(parents=True, exist_ok=True)
    items = []
    if "A" in args.parts:
        items += [(q["id"], q["stage"], [("new_question", q["text"])]) for q in questions]
    if "B" in args.parts:
        items += [(s["id"], s["stage"], s["turns"]) for s in SCENARIOS]
    if args.ids:
        items = [it for it in items if it[0] in args.ids]
    results = []
    for item_id, stage, turns in items:
        for mode in args.modes:
            results.append(await run_dialogue(mode, item_id, stage, turns))
            write_reports(out_dir, results, questions, load_stage2_answers())  # partial results survive a crash
    print(f"done: {out_dir}")


if __name__ == "__main__":
    asyncio.run(main())
