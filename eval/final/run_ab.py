"""Before vs after: the same inputs through the AI TA with the ADVANCED features off and on.

    python eval/final/run_ab.py                          # both configs, all inputs (real models)
    python eval/final/run_ab.py --config after --only stuck --limit 2
    python eval/final/run_ab.py --mock                   # no servers: fake LLM, tests the harness

Configs (env vars read by backend/app/config.py, prefix AITA_):
  before  BASIC / Stage-1-like: AUTO_TIER_ENABLED=false, TURN_PLAN_ENABLED=false, CRITIC_ENABLED=false
          (tiers move only by buttons, no TURN PLAN in the prompt, no judge/rewriter; the rule-based
          output check stays on)
  after   full ADVANCED: all three true

Inputs (all English):
  benchmark  the 10 real AI CUP questions of eval/benchmark/questions.md, one fresh thread each
  debug      the code-debug scenario of eval/scenarios/code_debug.py (5 turns, buttons as there)
  stuck      eval/final/stuck_scenarios.json: multi-turn dialogues, no buttons, expected tier per turn

Each config runs in its own SUBPROCESS (settings are read fresh), on its own copy of the KB
database and its own AITA_LOG_DIR (eval/cache/final_ab/...). Output, per run:
  eval/final/runs/<timestamp>/<config>.json   per-turn records (reply, tier + reason, planner flags,
                                              check, critic verdict/issues, blocked drafts, latency)
  eval/final/runs/<timestamp>/<config>.md     readable transcript
  eval/final/runs/<timestamp>/<config>_turns.jsonl   the hash-chained conversation log of that run
Then: score_stuck.py, critic_audit.py, blind.py (see README.md / GRADING.md).
"""

from __future__ import annotations

import argparse
import ast
import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUNS = HERE / "runs"
CACHE = ROOT / "eval" / "cache" / "final_ab"
SUITES = ("benchmark", "debug", "stuck")

CONFIGS = {
    "before": {"AITA_AUTO_TIER_ENABLED": "false", "AITA_TURN_PLAN_ENABLED": "false", "AITA_CRITIC_ENABLED": "false"},
    "after": {"AITA_AUTO_TIER_ENABLED": "true", "AITA_TURN_PLAN_ENABLED": "true", "AITA_CRITIC_ENABLED": "true"},
}
# settings recorded with every run; the first two are new and may be missing in an older backend
SETTING_KEYS = ("auto_tier_enabled", "turn_plan_enabled", "critic_enabled", "analyzer_enabled", "tutor_thinking",
                "provider", "model_label", "check_max_retries")


# ---------------------------------------------------------------- inputs

def load_benchmark() -> list[dict]:
    text = (ROOT / "eval" / "benchmark" / "questions.md").read_text(encoding="utf-8")
    parts = re.split(r"\n\*\*(Q\d+) \(([a-z]+)\)\.\*\* ", "\n" + text)
    out = []
    for i in range(1, len(parts), 3):
        qid, stage, body = parts[i], parts[i + 1], parts[i + 2].strip()
        out.append({"suite": "benchmark", "item": qid, "stage": stage, "lang": "en",
                    "turns": [{"action": "new_question", "message": body, "display": body}]})
    return out


def _literal_assigns(path: Path, names: set[str]) -> dict:
    """Constants from a script without running it (code_debug.py copies the DB at import time)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", None) in names:
            out[node.targets[0].id] = ast.literal_eval(node.value)
    return out


def load_debug() -> list[dict]:
    consts = _literal_assigns(ROOT / "eval" / "scenarios" / "code_debug.py", {"CODE", "MESSAGES", "BUGS"})
    turns = []
    for i, (action, text) in enumerate(consts["MESSAGES"]["en"]):
        message = f"{text}\n```python\n{consts['CODE']}\n```" if i == 0 else text
        turns.append({"action": action, "message": message, "display": message or "(More hints button)"})
    return [{"suite": "debug", "item": "code_debug_en", "stage": "modeling", "lang": "en", "turns": turns,
             "bugs": consts["BUGS"]}]


def load_stuck() -> list[dict]:
    data = json.loads((HERE / "stuck_scenarios.json").read_text(encoding="utf-8"))
    return [{"suite": "stuck", "item": sc["id"], "stage": sc["stage"], "lang": sc.get("lang", "en"),
             "turns": [{"action": "ask", "message": t["student"], "display": t["student"], "expect": t["expect"],
                        "expect_tier": t["tier"]} for t in sc["turns"]]}
            for sc in data["scenarios"]]


LOADERS = {"benchmark": load_benchmark, "debug": load_debug, "stuck": load_stuck}


def load_inputs(only: list[str] | None, limit: int | None) -> list[dict]:
    out = []
    for suite in only or SUITES:
        items = LOADERS[suite]()
        out += items[:limit] if limit else items
    return out


# ---------------------------------------------------------------- worker (one config, one process)

def _clip(text, n: int = 1500):
    if not isinstance(text, str):
        return text
    return text if len(text) <= n else text[:n] + " ...[clipped]"


def _turn_record(dialogue: dict, idx: int, turn: dict, events: list[dict], rec: dict | None,
                 latency: float, tutor_prompts: list[bool]) -> dict:
    answer = next((e for e in events if e["event"] == "answer"), None)
    error = next((e["message"] for e in events if e["event"] == "error"), None)
    auto = next((e for e in events if e["event"] == "state" and e.get("auto")), None)
    rec = rec if rec and rec.get("role") == "assistant" else {}
    check = (answer or {}).get("check") or rec.get("check") or {}
    info = check.get("info") or {}
    policy = rec.get("tier_policy") or {}
    analysis = rec.get("analysis") or {}
    critic_info = rec.get("critic")
    blocked = rec.get("blocked_attempts") or []
    reply = (answer or {}).get("content")
    critic_out = None
    judged = None
    if critic_info is not None:
        crit = critic_info.get("critique")
        by_critic = [b for b in blocked if b.get("blocked_by") == "critic"]
        if by_critic:
            judged = by_critic[-1]["draft"]
        elif check.get("fallback_stripped"):
            judged = next((b["draft"] for b in reversed(blocked) if b.get("blocked_by") == "output_check"), reply)
        else:
            judged = reply
        forced = critic_info.get("forced_by_output_check")
        # the JUDGE's own verdict: when the output check forced a rewrite, newer backends log the forced
        # critique and keep the judge's verdict in `judge_verdict` (older ones logged the judge's critique)
        own = critic_info["judge_verdict"] if "judge_verdict" in critic_info else (crit or {}).get("verdict")
        critic_out = {
            "verdict": own if crit else None,  # None = judge unreachable / unparsable
            "logged_verdict": crit.get("verdict") if crit else None,  # after forcing (what the info bar shows)
            # issues as logged; if forced, tier_violation also carries the output check's code-rule note
            "issues": {k: v for k, v in (crit or {}).items() if k not in ("verdict", "reasoning")} or None,
            "reasoning": _clip((crit or {}).get("reasoning"), 2500),
            "rewritten": critic_info.get("rewritten"),
            "forced_by_output_check": forced,
            "rewrite_rejected": critic_info.get("rewrite_rejected"),
        }
    return {
        "suite": dialogue["suite"], "item": dialogue["item"], "turn": idx + 1, "stage": dialogue["stage"],
        "action": turn["action"], "student": turn["display"],
        "expect": turn.get("expect"), "expect_tier": turn.get("expect_tier"),
        "reply": reply, "error": error,
        "tier": (answer or {}).get("tier"), "question_no": policy.get("question_no"),
        "tier_reason": info.get("tier_reason"), "tier_policy": policy or None,
        "auto_state_event": {"tier": auto["tier"], "question_no": auto["question_no"], "reason": auto["reason"]} if auto else None,
        "planner": {k: analysis.get(k) for k in ("kind", "same_problem", "stuck", "progress", "student_idea",
                                                  "tried", "next_step", "avoid", "wants_full_solution")} if analysis else None,
        "thinking": rec.get("thinking"), "debug_code": rec.get("debug_code"),
        "prompt_has_turn_plan": bool(tutor_prompts and tutor_prompts[0]), "tutor_calls": len(tutor_prompts),
        "check": {
            "passed_first_try": check.get("passed_first_try"), "regenerations": check.get("regenerations"),
            "fallback_stripped": check.get("fallback_stripped"), "final": check.get("final"),
            "blocked_by_check": info.get("check_blocked"),
        },
        "retries": [e["reasons"] for e in events if e["event"] == "retry"],
        "critic": critic_out, "judged_draft": judged,
        "blocked_attempts": blocked,
        "sources": [s.get("title") for s in info.get("sources") or []],
        "retrieval_degraded": rec.get("retrieval_degraded"),
        "latency_s": round(latency, 1),
    }


async def _run_dialogues(dialogues: list[dict], out_json: Path, meta: dict) -> list[dict]:
    from app.db import SessionLocal, init_db
    from app.models import ChatThread
    from app.tutor import logger, pipeline
    from app.tutor.pipeline import run_turn

    tutor_prompts: list[bool] = []
    inner = pipeline.chat

    async def spy(messages, **kw):  # the tutor's calls only (planner/critic use their own module's chat)
        tutor_prompts.append(any("TURN PLAN" in (m.get("content") or "") for m in messages))
        return await inner(messages, **kw)

    pipeline.chat = spy
    init_db()
    records: list[dict] = []
    for d in dialogues:
        with SessionLocal() as db:
            thread = ChatThread(lang=d["lang"])
            db.add(thread)
            db.commit()
            for i, turn in enumerate(d["turns"]):
                tutor_prompts.clear()
                t0 = time.perf_counter()
                try:
                    events = [e async for e in run_turn(db, thread, turn["action"], turn["message"], d["stage"], d["lang"])]
                except Exception as exc:  # noqa: BLE001 - keep the run going, record the failure
                    db.rollback()
                    events = [{"event": "error", "message": f"{type(exc).__name__}: {exc}"}]
                latency = time.perf_counter() - t0
                db.refresh(thread)
                logs = logger.read_records(thread.id)
                r = _turn_record(d, i, turn, events, logs[-1] if logs else None, latency, list(tutor_prompts))
                records.append(r)
                crit = (r["critic"] or {}).get("verdict")
                print(f"[{meta['config']}] {d['suite']}/{d['item']} t{i + 1} tier={r['tier']} q={r['question_no']} "
                      f"reason={r['tier_reason']!r} expect={r['expect']} critic={crit} {r['latency_s']}s"
                      + (f" ERROR {r['error']}" if r["error"] else ""), flush=True)
                out_json.write_text(json.dumps(meta | {"turns": records, "partial": True}, ensure_ascii=False, indent=1),
                                    encoding="utf-8")
    return records


def to_markdown(meta: dict, records: list[dict]) -> str:
    s = meta["settings"]
    lines = [f"# A/B run: {meta['config'].upper()} ({meta['started']}){' — MOCK LLM' if meta['mock'] else ''}", "",
             f"- env: `{json.dumps(meta['env'])}`",
             f"- effective settings: `{json.dumps(s)}`"]
    lines += [f"- WARNING: {w}" for w in meta.get("warnings", [])]
    current = None
    for r in records:
        key = (r["suite"], r["item"])
        if key != current:
            current = key
            lines += ["", f"## {r['suite']} / {r['item']} (stage {r['stage']})"]
        crit = r["critic"]
        head = (f"### Turn {r['turn']} [{r['action']}] tier {r['tier']} (q{r['question_no']}, reason: {r['tier_reason'] or '-'})"
                + (f", expected {r['expect']} -> tier {r['expect_tier']}" if r["expect"] else "") + f", {r['latency_s']} s")
        p = r["planner"] or {}
        lines += ["", head, "", f"**Student:** {_clip(r['student'], 600)}", "",
                  f"- planner: kind={p.get('kind')} same_problem={p.get('same_problem')} stuck={p.get('stuck')} "
                  f"progress={p.get('progress')} | TURN PLAN in prompt: {r['prompt_has_turn_plan']} | thinking: {r['thinking']}",
                  f"- output check: first try passed={r['check']['passed_first_try']}, regenerations={r['check']['regenerations']}, "
                  f"stripped={r['check']['fallback_stripped']}, retries={r['retries']}",
                  "- judge: " + ("off" if crit is None else
                                 f"verdict={crit['verdict']} rewritten={crit['rewritten']} issues={json.dumps(crit['issues'], ensure_ascii=False)}"
                                 + (f" forced_by_output_check={crit['forced_by_output_check']}" if crit.get('forced_by_output_check') else "")
                                 + (f" rewrite_rejected={crit['rewrite_rejected']}" if crit.get('rewrite_rejected') else ""))]
        if r["error"]:
            lines.append(f"- **ERROR:** {r['error']}")
        lines += ["", "**TA:**", "", r["reply"] or "(no reply)"]
        for b in r["blocked_attempts"]:
            why = b.get("reasons") if b.get("blocked_by") == "output_check" else b.get("issues")
            lines += ["", f"<details><summary>blocked draft #{b.get('attempt')} by {b.get('blocked_by')}: "
                          f"{_clip(json.dumps(why, ensure_ascii=False), 300)}</summary>", "", b.get("draft") or "", "", "</details>"]
    return "\n".join(lines) + "\n"


def worker(args) -> int:
    run_dir = Path(args.run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    config = args.config
    cache = CACHE / f"{run_dir.name}-{config}"
    shutil.rmtree(cache, ignore_errors=True)
    cache.mkdir(parents=True)
    src_db = Path(args.db) if args.db else ROOT / "backend" / "data" / "aita.db"
    warnings = []
    if src_db.exists():
        shutil.copy(src_db, cache / "aita.db")
    elif args.mock:
        warnings.append(f"no KB database at {src_db}: empty knowledge base (mock run)")
    else:
        print(f"ERROR: KB database not found: {src_db} (pass --db PATH)", file=sys.stderr)
        return 2
    os.environ["AITA_DATABASE_PATH"] = str(cache / "aita.db")
    os.environ["AITA_LOG_DIR"] = str(cache / "logs")
    os.environ.setdefault("AITA_OLLAMA_WARMUP", "false")
    sys.path.insert(0, str(ROOT / "backend"))
    sys.path.insert(0, str(HERE))

    from app.config import settings
    from app.tutor import logger

    if args.mock:
        import mock_llm
        mock_llm.install()
    eff = {k: getattr(settings, k, None) for k in SETTING_KEYS}
    want = {k.removeprefix("AITA_").lower(): v == "true" for k, v in CONFIGS[config].items()}
    for key, value in want.items():
        if eff.get(key) is None:
            warnings.append(f"backend has no setting `{key}`: AITA_{key.upper()} was ignored, so this flag did NOT "
                            "change between the configs (update the backend and re-run)")
        elif eff[key] != value:
            warnings.append(f"`{key}` is {eff[key]} but config {config} wants {value} (backend/.env override?)")
    for w in warnings:
        print(f"[{config}] WARNING: {w}", flush=True)

    meta = {"config": config, "env": CONFIGS[config], "settings": eff, "mock": bool(args.mock), "warnings": warnings,
            "started": datetime.now().isoformat(timespec="seconds"), "kb_db": str(src_db),
            "suites": args.only or list(SUITES), "limit": args.limit}
    dialogues = load_inputs(args.only, args.limit)
    out_json = run_dir / f"{config}.json"
    records = asyncio.run(_run_dialogues(dialogues, out_json, meta))
    ok, n, msg = logger.verify()
    meta |= {"finished": datetime.now().isoformat(timespec="seconds"), "log_verify": {"ok": ok, "records": n, "message": msg},
             "debug_bugs": next((d["bugs"] for d in dialogues if d["suite"] == "debug"), None)}
    out_json.write_text(json.dumps(meta | {"turns": records}, ensure_ascii=False, indent=1), encoding="utf-8")
    (run_dir / f"{config}.md").write_text(to_markdown(meta, records), encoding="utf-8")
    if logger.log_path().exists():
        shutil.copy(logger.log_path(), run_dir / f"{config}_turns.jsonl")
    errors = sum(1 for r in records if r["error"])
    print(f"[{config}] {len(records)} turns, {errors} errors, log chain {msg}; saved {out_json}", flush=True)
    return 0


# ---------------------------------------------------------------- orchestrator

def summary(run_dir: Path) -> str:
    lines = [f"# A/B run summary ({run_dir.name})", "",
             "| config | turns | errors | mean latency s | auto tier changes | TURN PLAN in prompt | check blocked first draft | judge rewrite / pass / none | warnings |",
             "|---|---|---|---|---|---|---|---|---|"]
    for config in CONFIGS:
        path = run_dir / f"{config}.json"
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        t = data["turns"]
        lat = [r["latency_s"] for r in t if not r["error"]]
        crit = [r["critic"]["verdict"] for r in t if r["critic"] is not None]
        mean = f"{sum(lat) / len(lat):.1f}" if lat else "-"
        lines.append(
            f"| {config}{' (mock)' if data['mock'] else ''} | {len(t)} | {sum(1 for r in t if r['error'])} | {mean} | "
            f"{sum(1 for r in t if r['auto_state_event'])} | {sum(1 for r in t if r['prompt_has_turn_plan'])} | "
            f"{sum(1 for r in t if r['check']['passed_first_try'] is False)} | "
            f"{crit.count('rewrite')} / {crit.count('pass')} / {crit.count(None)} | {len(data.get('warnings', []))} |")
    for config in CONFIGS:
        path = run_dir / f"{config}.json"
        if path.exists():
            lines += [f"- {config} WARNING: {w}" for w in json.loads(path.read_text(encoding="utf-8")).get("warnings", [])]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", choices=["before", "after", "both"], default="both")
    ap.add_argument("--only", nargs="+", choices=SUITES, help="run only these input suites")
    ap.add_argument("--limit", type=int, help="first N items of each suite (questions / dialogues)")
    ap.add_argument("--mock", action="store_true", help="fake LLM + no embed server (tests the harness only)")
    ap.add_argument("--db", help="KB database to copy (default backend/data/aita.db)")
    ap.add_argument("--run-dir", help="write into this run folder (default eval/final/runs/<timestamp>)")
    ap.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if args.worker:
        return worker(args)

    run_dir = Path(args.run_dir) if args.run_dir else RUNS / (datetime.now().strftime("%Y%m%d-%H%M%S") + ("-mock" if args.mock else ""))
    run_dir.mkdir(parents=True, exist_ok=True)
    configs = list(CONFIGS) if args.config == "both" else [args.config]
    rc = 0
    for config in configs:
        cmd = [sys.executable, str(Path(__file__).resolve()), "--worker", "--config", config, "--run-dir", str(run_dir)]
        if args.only:
            cmd += ["--only", *args.only]
        if args.limit:
            cmd += ["--limit", str(args.limit)]
        if args.mock:
            cmd.append("--mock")
        if args.db:
            cmd += ["--db", args.db]
        env = os.environ | CONFIGS[config] | {"PYTHONIOENCODING": "utf-8"}
        print(f"=== {config}: {' '.join(f'{k}={v}' for k, v in CONFIGS[config].items())}", flush=True)
        t0 = time.perf_counter()
        code = subprocess.run(cmd, env=env, cwd=str(ROOT)).returncode
        print(f"=== {config} finished in {time.perf_counter() - t0:.0f} s (exit {code})", flush=True)
        rc = rc or code
    text = summary(run_dir)
    if (run_dir / "after.json").exists() or (run_dir / "before.json").exists():
        sys.path.insert(0, str(HERE))
        from score_stuck import score_run
        stuck = score_run(run_dir)
        if stuck:
            text += "\n" + stuck
            (run_dir / "stuck_scores.md").write_text(stuck, encoding="utf-8")
    (run_dir / "summary.md").write_text(text, encoding="utf-8")
    print(text)
    print(f"run folder: {run_dir}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
