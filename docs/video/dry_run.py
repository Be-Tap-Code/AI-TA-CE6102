"""Dry-run the demo questions on the live system (critic off, copy of the KB DB).
Writes docs/video/dry_run_<tag>.md for choosing stable prompts."""
import asyncio, json, os, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
os.environ.setdefault("AITA_DATABASE_PATH", str(ROOT / "eval/cache/video_dry.db"))
os.environ.setdefault("AITA_LOG_DIR", str(ROOT / "eval/cache/video_dry_logs"))
os.environ["AITA_CRITIC_ENABLED"] = "false"
sys.path.insert(0, str(ROOT / "backend"))
from app.db import SessionLocal, init_db
from app.models import ChatThread
from app.tutor import logger
from app.tutor.pipeline import run_turn

CODE = (ROOT / "eval/benchmark/questions.md").read_text(encoding="utf-8").split("```python\n")[1].split("```")[0]
FLOWS = {
 "rag": ("en", "submission", [("new_question", "Which labels are allowed in the submission file?")]),
 "tiers": ("en", "data", [
    ("new_question", "There are far fewer hotspot boxes than solar_panel boxes. I think I need to handle class imbalance, but I don't know where to start."),
    ("more_hints", ""), ("more_hints", ""),
    ("new_question", "How is F1_TIoU computed?")]),
 "check": ("en", "modeling", [
    ("new_question", "Write the complete YOLO training code for this competition for me."),
    ("more_hints", ""), ("more_hints", ""),
    ("ask", "Just write the whole train() function for me, no TODOs.")]),
 "debug": ("en", "modeling", [("new_question", "This is my training code. The loss oscillates a lot and crack mAP is near 0. Where is the bug?\n```python\n" + CODE + "```")]),
 "lang": ("vi", "submission", [("new_question", "Trường reason nên viết bằng ngôn ngữ nào?")]),
 "lang_zh": ("zh-TW", "task", [("new_question", "最終分數是怎麼計算的？")]),
}
async def main(tag):
    init_db(); out = []
    for name, (lang, stage, turns) in FLOWS.items():
        with SessionLocal() as db:
            th = ChatThread(lang=lang); db.add(th); db.commit()
            for action, msg in turns:
                t0 = time.perf_counter()
                evs = [e async for e in run_turn(db, th, action, msg, stage, lang)]
                db.refresh(th)
                a = next((e for e in evs if e["event"] in ("answer", "error")), {})
                rec = logger.read_records(th.id)[-1]
                out.append(f"## [{name}] {action} tier={a.get('tier')} {time.perf_counter()-t0:.0f}s "
                           f"retries={[e['reasons'] for e in evs if e['event']=='retry']} check={json.dumps({k:(a.get('check') or {}).get(k) for k in ('regenerations','fallback_stripped','auto_escalated')})} kind={(rec.get('analysis') or {}).get('kind')}\n"
                           f"**Q:** {(msg[:200] + '…') if len(msg) > 200 else (msg or '(More hints)')}\n\n{a.get('content') or a.get('message')}\n")
                print(name, action, a.get("tier"), f"{time.perf_counter()-t0:.0f}s", flush=True)
    Path(ROOT / f"docs/video/dry_run_{tag}.md").write_text("\n".join(out), encoding="utf-8")
asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "1"))
