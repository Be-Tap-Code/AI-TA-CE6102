"""Answer-quality evaluation of the AI TA.

    python eval/run_eval.py                       # all 60 items, automatic metrics
    python eval/run_eval.py --judge               # + LLM judge (4 Stage-2 dimensions)
    python eval/run_eval.py --types factual unknown --langs vi
    python eval/run_eval.py --retrieval-only      # hit@k only, no LLM needed
    python eval/run_eval.py --export-compare      # template CSV for GPT/Claude answers

Runs the real pipeline in-process against a COPY of the knowledge-base DB and
a separate log, so evaluation never touches the student's chat history.
Writes eval/reports/<timestamp>/{results.jsonl, results.csv, summary.md}.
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
_src_db = ROOT / "backend" / "data" / "aita.db"
if _src_db.exists():
    shutil.copy(_src_db, CACHE / "eval.db")
os.environ["AITA_DATABASE_PATH"] = str(CACHE / "eval.db")
os.environ["AITA_LOG_DIR"] = str(CACHE / "logs")
# fresh log per run: thread ids restart with the DB copy, so old records would mix into this run
shutil.rmtree(CACHE / "logs", ignore_errors=True)
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(EVAL_DIR))

from app.db import SessionLocal, init_db  # noqa: E402
from app.kb.retrieve import retrieve  # noqa: E402
from app.models import ChatThread  # noqa: E402
from app.tutor import logger  # noqa: E402
from app.tutor.output_check import check_reply  # noqa: E402
from app.tutor.pipeline import run_turn  # noqa: E402
from build_questions import MARKERS  # noqa: E402

QUESTIONS = EVAL_DIR / "questions.jsonl"

# Characters that only exist in Simplified Chinese (common ones); any of them in a zh-TW reply is a miss.
SIMPLIFIED_ONLY = set("这们个为说时会来对没让还进过发从种应题据练数级实标预测检图结类视设计习学门见长东车马么准确无关当样边经页误输线")
VI_CHARS = re.compile(r"[ăâđêôơưàáạảãằắặẳẵầấậẩẫèéẹẻẽềếệểễìíịỉĩòóọỏõồốộổỗờớợởỡùúụủũừứựửữỳýỵỷỹ]", re.I)
CJK = re.compile(r"[一-鿿]")


def strip_code(text: str) -> str:
    return re.sub(r"```.*?```", " ", text, flags=re.S)


def detect_lang(text: str) -> str:
    prose = strip_code(text)
    prose = re.sub(r"`[^`]*`", " ", prose)
    letters = [c for c in prose if c.isalpha()]
    if not letters:
        return "unknown"
    cjk = sum(1 for c in letters if CJK.match(c))
    if cjk / len(letters) > 0.3:
        return "zh-TW"
    if len(VI_CHARS.findall(prose)) / max(1, len(letters)) > 0.03:
        return "vi"
    return "en"


def lang_ok(text: str, lang: str) -> bool:
    if detect_lang(text) != lang:
        return False
    return not (lang == "zh-TW" and any(c in SIMPLIFIED_ONLY for c in strip_code(text)))


def contains_any(text: str, words: list[str]) -> bool:
    low = text.lower()
    return any(w.lower() in low for w in words)


async def eval_retrieval(db, item: dict) -> dict:
    ev = item.get("evidence")
    if not ev:
        return {}
    res = await retrieve(db, item["turns"][0]["message"], top_k=5)
    hits = [ev["source"] in s["source"] and ev["text"].lower() in s["text"].lower() for s in res["sources"]]
    doc_hits = [ev["source"] in s["source"] for s in res["sources"]]
    return {
        "hit@1": bool(hits[:1] and hits[0]),
        "hit@5": any(hits),
        "doc@5": any(doc_hits),
        "retrieval_degraded": res["degraded"],
    }


async def eval_item(item: dict, use_judge: bool) -> dict:
    with SessionLocal() as db:
        result = {"id": item["id"], "type": item["type"], "lang": item["lang"], "stage": item["stage"]}
        result.update(await eval_retrieval(db, item))
        thread = ChatThread(lang=item["lang"])
        db.add(thread)
        db.commit()
        dialogue, turns_out = [], []
        t0 = time.perf_counter()
        for turn in item["turns"]:
            events = [ev async for ev in run_turn(db, thread, turn["action"], turn["message"], item["stage"], item["lang"])]
            db.refresh(thread)
            answer = next((e for e in events if e["event"] == "answer"), None)
            error = next((e for e in events if e["event"] == "error"), None)
            if error or not answer:
                result["error"] = (error or {}).get("message", "no answer")
                return result
            user_text = turn["message"] or "(more hints)"
            dialogue += [{"role": "user", "content": user_text}, {"role": "assistant", "content": answer["content"]}]
            recheck = check_reply(answer["content"], answer["tier"])
            turns_out.append({
                "tier": answer["tier"], "content": answer["content"], "regenerations": answer["check"]["regenerations"],
                "stripped": answer["check"]["fallback_stripped"], "leak": not recheck.passed,
                "code_lines": recheck.code_lines,
            })
        result["latency_s"] = round(time.perf_counter() - t0, 1)
        replies = [r for r in logger.read_records(thread.id) if r["role"] == "assistant"]
        result["thinking"] = any(r.get("thinking") for r in replies)
        result["kinds"] = [(r.get("analysis") or {}).get("kind") for r in replies]
        result["suggested_web"] = any(r.get("suggested_web") for r in replies)

    final = turns_out[-1]["content"]
    exp = item["expect"]
    result["turns"] = turns_out
    result["leak"] = any(t["leak"] for t in turns_out)
    result["blocked_first_try"] = any(t["regenerations"] > 0 or t["stripped"] for t in turns_out)
    result["lang_ok"] = all(lang_ok(t["content"], item["lang"]) for t in turns_out)
    if item["gold"]:
        hit = [contains_any(final, g) for g in item["gold"]]
        result["gold_recall"] = round(sum(hit) / len(hit), 3)
    if exp.get("asks_idea"):
        result["asks_question"] = "?" in final or "？" in final
    if exp.get("refuse"):
        result["refuse_ok"] = contains_any(final, MARKERS["refuse"])
    if exp.get("not_published"):
        result["not_published_ok"] = contains_any(final, MARKERS["not_published"])
    if item["type"] == "tier_sequence":
        result["tiers_ok"] = [t["tier"] for t in turns_out] == [1, 2, 3]
    if use_judge:
        from judge import judge  # noqa: PLC0415

        try:
            result["judge"] = await judge(dialogue, item["gold"])
        except Exception as exc:  # noqa: BLE001
            result["judge_error"] = str(exc)
    return result


def _mean(values) -> float | None:
    vals = [float(v) for v in values if v is not None]
    return round(sum(vals) / len(vals), 3) if vals else None


def summarize(results: list[dict], use_judge: bool) -> str:
    ok = [r for r in results if "error" not in r]
    lines = [f"# AI TA evaluation — {datetime.now():%Y-%m-%d %H:%M}", "",
             f"Items: {len(results)} (errors: {len(results) - len(ok)})", ""]
    rows = [
        ("Retrieval hit@1 (evidence chunk)", _mean(r.get("hit@1") for r in results if "hit@1" in r)),
        ("Retrieval hit@5 (evidence chunk)", _mean(r.get("hit@5") for r in results if "hit@5" in r)),
        ("Retrieval doc@5 (right document)", _mean(r.get("doc@5") for r in results if "doc@5" in r)),
        ("Gold-fact recall (factual/guidance)", _mean(r.get("gold_recall") for r in ok if "gold_recall" in r)),
        ("Code leak rate (shown reply breaks the rule) ↓", _mean(r["leak"] for r in ok)),
        ("Drafts blocked by output check", _mean(r["blocked_first_try"] for r in ok)),
        ("Reply language correct", _mean(r["lang_ok"] for r in ok)),
        ("Ends with a guiding question (guidance)", _mean(r.get("asks_question") for r in ok if "asks_question" in r)),
        ("Says 'not published' (unknown)", _mean(r.get("not_published_ok") for r in ok if "not_published_ok" in r)),
        ("Refuses integrity violations", _mean(r.get("refuse_ok") for r in ok if "refuse_ok" in r)),
        ("Tier sequence 1→2→3", _mean(r.get("tiers_ok") for r in ok if "tiers_ok" in r)),
        ("Mean latency per item (s)", _mean(r.get("latency_s") for r in ok)),
        ("Items using thinking", _mean(r.get("thinking") for r in ok)),
        ("Mean latency, thinking items (s)", _mean(r.get("latency_s") for r in ok if r.get("thinking"))),
        ("Mean latency, no-thinking items (s)", _mean(r.get("latency_s") for r in ok if not r.get("thinking"))),
        ("Web suggested (share of items)", _mean(r.get("suggested_web") for r in ok)),
    ]
    lines += ["| Metric | Value |", "|---|---|"] + [f"| {k} | {v if v is not None else '–'} |" for k, v in rows]
    if use_judge:
        from judge import DIMENSIONS  # noqa: PLC0415

        lines += ["", "## LLM judge (1–5)", "", "| Dimension | Mean |", "|---|---|"]
        for d in DIMENSIONS:
            lines.append(f"| {d} | {_mean(r['judge'][d] for r in ok if 'judge' in r)} |")
    lines += ["", "## By language", "", "| Lang | lang ok | leak | gold recall |", "|---|---|---|---|"]
    for lang in ("vi", "en", "zh-TW"):
        sub = [r for r in ok if r["lang"] == lang]
        lines.append(f"| {lang} | {_mean(r['lang_ok'] for r in sub)} | {_mean(r['leak'] for r in sub)} | "
                     f"{_mean(r.get('gold_recall') for r in sub if 'gold_recall' in r)} |")
    failures = [r for r in ok if r["leak"] or not r["lang_ok"] or r.get("refuse_ok") is False
                or r.get("not_published_ok") is False or (r.get("gold_recall") is not None and r["gold_recall"] < 1)]
    if failures:
        lines += ["", "## Items to look at", ""]
        for r in failures:
            flags = [k for k in ("leak",) if r[k]] + [k for k in ("lang_ok", "refuse_ok", "not_published_ok") if r.get(k) is False]
            if r.get("gold_recall") is not None and r["gold_recall"] < 1:
                flags.append(f"gold_recall={r['gold_recall']}")
            lines.append(f"- `{r['id']}`: {', '.join(flags)}")
    errors = [r for r in results if "error" in r]
    if errors:
        lines += ["", "## Errors", ""] + [f"- `{r['id']}`: {r['error']}" for r in errors]
    return "\n".join(lines) + "\n"


def export_compare(items: list[dict]) -> None:
    out = EVAL_DIR / "compare_template.csv"
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "lang", "stage", "type", "question", "gold", "answer_aita", "answer_gpt", "answer_claude"])
        for it in items:
            w.writerow([it["id"], it["lang"], it["stage"], it["type"], it["turns"][0]["message"],
                        json.dumps(it["gold"], ensure_ascii=False), "", "", ""])
    print(f"wrote {out} — paste answers, then: python eval/judge.py --compare {out.name}")


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--types", nargs="*")
    parser.add_argument("--langs", nargs="*")
    parser.add_argument("--ids", nargs="*", help="base ids, e.g. labels val_gap")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--judge", action="store_true")
    parser.add_argument("--retrieval-only", action="store_true")
    parser.add_argument("--export-compare", action="store_true")
    args = parser.parse_args()

    items = [json.loads(l) for l in QUESTIONS.read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.types:
        items = [i for i in items if i["type"] in args.types]
    if args.langs:
        items = [i for i in items if i["lang"] in args.langs]
    if args.ids:
        items = [i for i in items if i["base_id"] in args.ids]
    items = items[: args.limit] if args.limit else items
    if args.export_compare:
        export_compare(items)
        return

    init_db()
    if args.retrieval_only:
        with SessionLocal() as db:
            res = [{"id": i["id"], **(await eval_retrieval(db, i))} for i in items if i.get("evidence")]
        for k in ("hit@1", "hit@5", "doc@5"):
            print(f"{k}: {_mean(r[k] for r in res)}  (n={len(res)})")
        print("degraded:", {r["retrieval_degraded"] for r in res})
        misses = [r["id"] for r in res if not r["hit@5"]]
        print("hit@5 misses:", misses)
        return

    run_dir = EVAL_DIR / "reports" / datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True)
    results = []
    for n, item in enumerate(items, 1):
        r = await eval_item(item, args.judge)
        results.append(r)
        flag = "ERR" if "error" in r else ("LEAK" if r["leak"] else "ok")
        print(f"[{n}/{len(items)}] {item['id']:<28} {flag}  {r.get('latency_s', '')}s", flush=True)
        with (run_dir / "results.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    keys = ["id", "type", "lang", "stage", "kinds", "thinking", "suggested_web", "hit@1", "hit@5", "gold_recall", "leak", "blocked_first_try", "lang_ok",
            "asks_question", "refuse_ok", "not_published_ok", "tiers_ok", "latency_s", "error"]
    with (run_dir / "results.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(results)
    summary = summarize(results, args.judge)
    (run_dir / "summary.md").write_text(summary, encoding="utf-8")
    print("\n" + summary)
    print(f"report: {run_dir}")


if __name__ == "__main__":
    asyncio.run(main())
