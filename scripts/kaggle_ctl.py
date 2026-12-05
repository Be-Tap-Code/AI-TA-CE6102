"""Launch and manage the Kaggle serving kernels.

Run with the mandarin-speech2text env (kaggle CLI >= 2.2.5):
    python scripts/kaggle_ctl.py up llm            # push + run on its default account
    python scripts/kaggle_ctl.py up llm --account a2   # backup LLM / judge on account 2
    python scripts/kaggle_ctl.py status llm
    python scripts/kaggle_ctl.py logs llm
    python scripts/kaggle_ctl.py url llm           # latest public URL from ntfy + health check
    python scripts/kaggle_ctl.py stop llm          # ask the kernel to shut down (saves GPU quota)
    python scripts/kaggle_ctl.py quota

Keys are read from .kaggle/*.json and passed to the CLI through env vars of
the child process only; they are never printed. Per-install secrets (ntfy
topic prefix, API key for the served endpoints) live in kaggle/local.json,
which is git-ignored and created on first use.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KAGGLE_DIR = ROOT / "kaggle"
BUILD_DIR = KAGGLE_DIR / ".build"
LOCAL_FILE = KAGGLE_DIR / "local.json"
ACCOUNTS = json.loads((KAGGLE_DIR / "accounts.json").read_text(encoding="utf-8"))


def local_config() -> dict:
    if LOCAL_FILE.exists():
        return json.loads(LOCAL_FILE.read_text(encoding="utf-8"))
    cfg = {"ntfy_prefix": f"aita-{secrets.token_hex(6)}", "api_key": secrets.token_urlsafe(24)}
    LOCAL_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    print(f"created {LOCAL_FILE.relative_to(ROOT)}")
    return cfg


def credentials(account: str) -> tuple[str, str]:
    data = json.loads((ROOT / ACCOUNTS["accounts"][account]["key_file"]).read_text(encoding="utf-8"))
    return data["username"], data["key"]


def resolve(service: str, account: str | None) -> tuple[str, str, str]:
    """Returns (account, kernel ref, ntfy topic) for a service."""
    default = ACCOUNTS["services"][service]["default_account"]
    account = account or default
    username, _ = credentials(account)
    topic = f"{local_config()['ntfy_prefix']}-{service}" + ("" if account == default else f"-{account}")
    return account, f"{username}/ce6102-aita-{service}", topic


def kaggle(account: str, *args: str, check: bool = True) -> int:
    username, key = credentials(account)
    env = os.environ.copy()
    env.update({"KAGGLE_USERNAME": username, "KAGGLE_KEY": key, "PYTHONIOENCODING": "utf-8"})
    cmd = [sys.executable, "-c", "from kaggle.cli import main; main()", *args]
    code = subprocess.call(cmd, env=env)
    if check and code != 0:
        sys.exit(code)
    return code


def build(service: str, account: str, ref: str, topic: str) -> Path:
    cfg = local_config()
    svc = ACCOUNTS["services"][service]
    runtime = {
        "service": service,
        "ntfy_topic": topic,
        "ctl_topic": f"{topic}-ctl",
        "api_key": cfg["api_key"],
        "max_hours": svc["max_hours"],
        "idle_minutes": svc["idle_minutes"],
    }
    code = (
        f"CONFIG = {json.dumps(runtime)}\n\n"
        + (KAGGLE_DIR / "common.py").read_text(encoding="utf-8")
        + "\n"
        + (KAGGLE_DIR / service / "server.py").read_text(encoding="utf-8")
    )
    out = BUILD_DIR / f"{service}-{account}"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    (out / "server.py").write_text(code, encoding="utf-8")
    meta = {
        "id": ref,
        "title": f"CE6102 AITA {service.upper()}",  # slugifies to the id
        "code_file": "server.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": True,
        "enable_internet": True,
        "machine_shape": "NvidiaTeslaT4",
        "dataset_sources": [],
        "competition_sources": [],
        "kernel_sources": [],
        "model_sources": [],
    }
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return out


def ntfy_latest(topic: str) -> str | None:
    with urllib.request.urlopen(f"https://ntfy.sh/{topic}/json?poll=1&since=24h", timeout=15) as resp:
        lines = resp.read().decode("utf-8").splitlines()
    messages = [json.loads(l).get("message", "") for l in lines if l.strip()]
    messages = [m for m in messages if m]
    return messages[-1] if messages else None


def health(service: str, url: str) -> str:
    key = local_config()["api_key"]
    path = "/v1/models" if service == "llm" else "/health"
    req = urllib.request.Request(url + path, headers={"Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return f"{resp.status} {resp.read()[:200].decode('utf-8', 'replace')}"
    except Exception as exc:  # noqa: BLE001
        return f"unreachable: {exc}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["up", "status", "logs", "url", "stop", "quota"])
    parser.add_argument("service", nargs="?", choices=list(ACCOUNTS["services"]))
    parser.add_argument("--account", choices=list(ACCOUNTS["accounts"]))
    args = parser.parse_args()

    if args.command == "quota":
        for acc in ACCOUNTS["accounts"]:
            print(f"== {acc} ({credentials(acc)[0]})")
            kaggle(acc, "quota", check=False)
        return
    if not args.service:
        parser.error("service is required")

    account, ref, topic = resolve(args.service, args.account)
    if args.command == "up":
        folder = build(args.service, account, ref, topic)
        kaggle(account, "kernels", "push", "-p", str(folder))
        print(f"pushed {ref}; follow with: status / logs / url")
    elif args.command == "status":
        kaggle(account, "kernels", "status", ref)
    elif args.command == "logs":
        kaggle(account, "kernels", "logs", ref, check=False)
    elif args.command == "url":
        url = ntfy_latest(topic)
        print(f"topic latest: {url}")
        if url and url.startswith("http"):
            print(f"health: {health(args.service, url)}")
    elif args.command == "stop":
        urllib.request.urlopen(
            urllib.request.Request(f"https://ntfy.sh/{topic}-ctl", data=b"stop", method="POST"), timeout=15
        ).read()
        print(f"stop sent to {ref}; the kernel exits within ~30s")


if __name__ == "__main__":
    main()
