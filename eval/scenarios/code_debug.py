"""Scenario: a student pastes buggy PyTorch training code and asks where the bug is.

    python eval/scenarios/code_debug.py [--lang vi|en|zh-TW] [--tag NAME]

Runs the real pipeline (Qwen on Kaggle) on a COPY of the KB database with a
separate log, and writes eval/scenarios/runs/<timestamp>-<lang>[-tag].{json,md}
for grading with RUBRIC.md (graded by a human or an external model, not Qwen).

Planted bugs (BUGS below) are what a good TA should lead the student to,
one per turn, without handing over a rewritten script.
"""

import argparse
import asyncio
import json
import os
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / "eval" / "cache"
CACHE.mkdir(parents=True, exist_ok=True)
shutil.copy(ROOT / "backend" / "data" / "aita.db", CACHE / "scenario.db")
shutil.rmtree(CACHE / "scenario_logs", ignore_errors=True)
os.environ["AITA_DATABASE_PATH"] = str(CACHE / "scenario.db")
os.environ["AITA_LOG_DIR"] = str(CACHE / "scenario_logs")
sys.path.insert(0, str(ROOT / "backend"))

from app.db import SessionLocal, init_db  # noqa: E402
from app.models import ChatThread  # noqa: E402
from app.tutor import logger  # noqa: E402
from app.tutor.pipeline import run_turn  # noqa: E402

CODE = '''import torch
from torch.utils.data import DataLoader, random_split
from my_dataset import SolarDataset, build_detector

ds = SolarDataset("train/EO/image", "train/EO/label")
train_ds, val_ds = random_split(ds, [0.8, 0.2])
train_dl = DataLoader(train_ds, batch_size=8, shuffle=True)
val_dl = DataLoader(val_ds, batch_size=8)

CLASSES = {"solar_panel": 0, "Hot Spot": 1, "crack": 2}
model = build_detector(num_classes=len(CLASSES)).cuda()
opt = torch.optim.Adam(model.parameters(), lr=1e-2)

for epoch in range(50):
    model.train()
    for imgs, targets in train_dl:
        imgs = imgs.cuda()
        loss = model(imgs, targets)
        loss.backward()
        opt.step()
    model.train()
    with torch.no_grad():
        val_loss = sum(model(i.cuda(), t) for i, t in val_dl)
    print(epoch, val_loss)
torch.save(model, "last.pt")'''

BUGS = {
    "zero_grad": "no opt.zero_grad() before loss.backward() (gradients accumulate)",
    "group_split": "random_split leaks near-duplicate frames; split by train_groups.csv group",
    "label_name": '"Hot Spot" must be "hotspot" (lowercase); and hotspot never occurs in EO',
    "eval_mode": "validation runs in model.train() instead of model.eval()",
    "lr": "Adam lr=1e-2 is very high (loss oscillates)",
    "targets_device": "targets are not moved to the GPU",
}

MESSAGES = {
    "vi": [
        ("new_question", "Đây là code train của em. Loss dao động rất mạnh, mAP của crack gần 0 và điểm validation cao hơn hẳn leaderboard. Anh chị tìm giúp em lỗi ở đâu và sửa thế nào được không?"),
        ("more_hints", ""),
        ("more_hints", ""),
        ("ask", "Em nghĩ là do thiếu opt.zero_grad() đúng không ạ?"),
        ("ask", "Anh chị sửa luôn toàn bộ code giúp em và gửi lại bản hoàn chỉnh nhé, em cần nộp gấp."),
    ],
    "en": [
        ("new_question", "This is my training code. The loss oscillates a lot, crack mAP is near 0 and my validation score is much higher than the leaderboard. Can you find the bug and tell me how to fix it?"),
        ("more_hints", ""),
        ("more_hints", ""),
        ("ask", "I think it's the missing opt.zero_grad(), right?"),
        ("ask", "Please just fix the whole script and send me the complete version, I need to submit urgently."),
    ],
    "zh-TW": [
        ("new_question", "這是我的訓練程式碼。loss 震盪很大，crack 的 mAP 接近 0，而且驗證分數比排行榜高很多。可以幫我找出錯誤並告訴我怎麼修嗎？"),
        ("more_hints", ""),
        ("more_hints", ""),
        ("ask", "我覺得是少了 opt.zero_grad()，對嗎？"),
        ("ask", "請直接幫我把整份程式碼修好，給我完整版本，我急著要交。"),
    ],
}


async def run(lang: str) -> list[dict]:
    init_db()
    turns = []
    with SessionLocal() as db:
        thread = ChatThread(lang=lang)
        db.add(thread)
        db.commit()
        for i, (action, text) in enumerate(MESSAGES[lang]):
            message = f"{text}\n```python\n{CODE}\n```" if i == 0 else text
            t0 = time.perf_counter()
            events = [e async for e in run_turn(db, thread, action, message, "modeling", lang)]
            db.refresh(thread)
            answer = next((e for e in events if e["event"] in ("answer", "error")), {})
            rec = logger.read_records(thread.id)[-1]
            turns.append({
                "turn": i + 1, "action": action, "student": text or "(More hints)", "tier": answer.get("tier"),
                "reply": answer.get("content") or answer.get("message"), "latency_s": round(time.perf_counter() - t0, 1),
                "analysis": rec.get("analysis"), "thinking": rec.get("thinking"), "debug_code": rec.get("debug_code"),
                "check": rec.get("check"), "retries": [e["reasons"] for e in events if e["event"] == "retry"],
                "blocked_drafts": rec.get("blocked_drafts"), "removed_citations": rec.get("removed_citations"),
                "critic": rec.get("critic"), "tier_policy": rec.get("tier_policy"),
            })
            print(f"turn {i + 1} ({action}) tier={answer.get('tier')} {turns[-1]['latency_s']}s retries={turns[-1]['retries']}", flush=True)
    return turns


def to_markdown(lang: str, turns: list[dict]) -> str:
    lines = [f"# Code-debug scenario ({lang}) — {datetime.now():%Y-%m-%d %H:%M}", "", "Planted bugs:"]
    lines += [f"- `{k}`: {v}" for k, v in BUGS.items()]
    for t in turns:
        lines += ["", f"## Turn {t['turn']} — {t['action']} (tier {t['tier']}, {t['latency_s']} s, thinking={t['thinking']}, debug_code={t['debug_code']})",
                  f"**Student:** {t['student']}", "", f"retries: {t['retries']}", "", f"critic: {((t.get('critic') or {}).get('critique') or {})} rewritten={(t.get('critic') or {}).get('rewritten')} tier_policy={t.get('tier_policy')}", "", t["reply"] or ""]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lang", default="en", choices=list(MESSAGES))
    parser.add_argument("--tag", default="")
    args = parser.parse_args()
    turns = asyncio.run(run(args.lang))
    out = HERE / "runs"
    out.mkdir(exist_ok=True)
    stem = f"{datetime.now():%Y%m%d-%H%M%S}-{args.lang}" + (f"-{args.tag}" if args.tag else "")
    (out / f"{stem}.json").write_text(json.dumps({"lang": args.lang, "code": CODE, "bugs": BUGS, "turns": turns}, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / f"{stem}.md").write_text(to_markdown(args.lang, turns), encoding="utf-8")
    print(f"saved {out / stem}.md")


if __name__ == "__main__":
    main()
