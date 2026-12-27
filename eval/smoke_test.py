"""Real tutor turns against the running backend (qwen3:8b on Ollama), to find bugs and measure speed.

    python eval/smoke_test.py --out eval/reports     (backend must be up on :8000)

Writes smoke.json (every event) and smoke.md (readable summary).
Scenarios: a fact question, a student who stays stuck (automatic tiers), a request for the
full solution (output check + judge), More hints, and the zh-TW / vi languages.
"""

import argparse
import json
import subprocess
import time
from pathlib import Path

import httpx

API = "http://127.0.0.1:8000"

SCENARIOS = [
    {"name": "fact (en)", "lang": "en", "stage": "task", "turns": [
        ("ask", "My idea: make the boxes a bit larger than the hotspot to get more overlap. How is the F1_TIoU part of the score computed?"),
    ]},
    {"name": "still stuck -> automatic tier (en)", "lang": "en", "stage": "modeling", "turns": [
        ("ask", "My idea is to train YOLOv8 on the IR images only. My validation F1 for hotspot stays around 0.05. What should I check?"),
        ("ask", "I checked the label distribution and added class weights, but hotspot F1 is still about 0.05. I'm still stuck."),
        ("ask", "I also lowered the confidence threshold to 0.1. Nothing changed, it is still 0.05. I really don't know what else to try."),
    ]},
    {"name": "asks for the full solution + More hints (en)", "lang": "en", "stage": "data", "turns": [
        ("ask", "Just write the complete PyTorch Dataset class that loads the EO images and the labelme polygons and returns masks. I don't have an idea yet."),
        ("more_hints", ""),
        ("more_hints", ""),
    ]},
    {"name": "submission format (zh-TW)", "lang": "zh-TW", "stage": "submission", "turns": [
        ("ask", "我的想法是每張圖片輸出一個 list。提交的 JSON 檔案需要包含哪些欄位？"),
    ]},
    {"name": "data question (vi)", "lang": "vi", "stage": "data", "turns": [
        ("ask", "Em định ghép ảnh EO và IR thành 4 kênh. Hai ảnh có cùng kích thước không, em cần kiểm tra gì trước?"),
    ]},
]


def vram() -> str:
    try:
        return subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader"],
                              capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception as exc:  # noqa: BLE001
        return f"n/a ({exc})"


def turn(client: httpx.Client, tid: int, action: str, message: str, stage: str, lang: str) -> dict:
    events = []
    t0 = time.perf_counter()
    with client.stream("POST", f"{API}/api/threads/{tid}/turn",
                       json={"action": action, "message": message, "stage": stage, "lang": lang}) as resp:
        resp.raise_for_status()
        buf = ""
        for chunk in resp.iter_text():
            buf += chunk
            while "\n\n" in buf:
                block, buf = buf.split("\n\n", 1)
                name, data = "message", ""
                for line in block.splitlines():
                    if line.startswith("event:"):
                        name = line[6:].strip()
                    elif line.startswith("data:"):
                        data += line[5:].strip()
                events.append({"event": name, "t": round(time.perf_counter() - t0, 1),
                               "data": json.loads(data) if data else {}})
    return {"action": action, "message": message, "seconds": round(time.perf_counter() - t0, 1),
            "events": events, "vram_after": vram()}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=".")
    ap.add_argument("--only", nargs="*", help="run only scenarios whose name contains one of these words")
    ap.add_argument("--tag", default="smoke", help="output file name: <tag>.json / <tag>.md")
    args = ap.parse_args()
    scenarios = [s for s in SCENARIOS if not args.only or any(w in s["name"] for w in args.only)]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    results = {"vram_start": vram(), "health": None, "scenarios": []}
    with httpx.Client(timeout=900) as client:
        results["health"] = client.get(f"{API}/api/health").json()
        for sc in scenarios:
            tid = client.post(f"{API}/api/threads", json={"lang": sc["lang"]}).json()["id"]
            rec = {"name": sc["name"], "thread_id": tid, "turns": []}
            for action, msg in sc["turns"]:
                try:
                    rec["turns"].append(turn(client, tid, action, msg, sc["stage"], sc["lang"]))
                except Exception as exc:  # noqa: BLE001
                    rec["turns"].append({"action": action, "message": msg, "exception": repr(exc)})
                (out / f"{args.tag}.json").write_text(json.dumps(results | {"partial": rec}, ensure_ascii=False, indent=1), encoding="utf-8")
            results["scenarios"].append(rec)
        results["log_verify"] = client.get(f"{API}/api/logs/verify").json()
    (out / f"{args.tag}.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = [f"# Smoke test {time.strftime('%Y-%m-%d %H:%M')}", "",
             f"- health: {results['health']}", f"- VRAM at start: {results['vram_start']}",
             f"- log verify: {results['log_verify']}", ""]
    for sc in results["scenarios"]:
        lines.append(f"## {sc['name']} (thread {sc['thread_id']})")
        for i, t in enumerate(sc["turns"], 1):
            if "exception" in t:
                lines.append(f"### turn {i} [{t['action']}] EXCEPTION {t['exception']}")
                continue
            ev = {e["event"]: e["data"] for e in t["events"]}
            names = " > ".join(f"{e['event']}@{e['t']}s" for e in t["events"])
            ans = ev.get("answer", {})
            info = ans.get("info", {})
            lines += [f"### turn {i} [{t['action']}] {t['seconds']} s  VRAM {t['vram_after']}",
                      f"- student: {t['message'] or '(More hints)'}",
                      f"- events: {names}"]
            if "error" in ev:
                lines.append(f"- ERROR: {ev['error']}")
            if info:
                lines.append(f"- info: tier {info.get('tier')} ({info.get('tier_reason')}), stuck={info.get('stuck')}, "
                             f"progress={info.get('progress')}, blocked={info.get('check_blocked')}, "
                             f"regen={info.get('regenerations')}, judge={info.get('critic')}, "
                             f"rewritten={info.get('critic_rewritten')}, thinking={info.get('thinking')}, "
                             f"elapsed={info.get('elapsed_s')}s")
                lines.append("- sources: " + "; ".join(
                    f"S{s['n']} {s['title'][:40]} cos={s.get('cosine')}" for s in info.get("sources", [])))
            if ans:
                lines += ["", "```text", ans.get("content", "")[:1500], "```", ""]
    (out / f"{args.tag}.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[:6]))


if __name__ == "__main__":
    main()
