# ---- common runtime for Kaggle serving kernels (prepended at push time) ----
# CONFIG is injected above this block by scripts/kaggle_ctl.py:
#   service, ntfy_topic, ctl_topic, api_key, max_hours, idle_minutes
#
# Lifecycle: start the model server -> open a cloudflared quick tunnel (no
# token, no request quota) -> publish the public URL to ntfy -> keep alive
# until one of: "stop" on the control topic, idle too long, max hours reached,
# or the server process dies. The kernel then exits, so GPU quota stops.
#
# Quick tunnels do not support SSE, so clients must call non-streaming.

import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request

START_TS = int(time.time())
WORKDIR = "/kaggle/working"


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def sh(cmd: str) -> None:
    log(f"$ {cmd}")
    proc = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    print((proc.stdout + proc.stderr)[-2000:], flush=True)
    if proc.returncode != 0:
        raise RuntimeError(f"command failed ({proc.returncode}): {cmd}")


def http_get(url: str, timeout: float = 5.0, headers: dict | None = None) -> str:
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "replace")


def ntfy_publish(topic: str, message: str) -> None:
    try:
        req = urllib.request.Request(f"https://ntfy.sh/{topic}", data=message.encode("utf-8"), method="POST")
        urllib.request.urlopen(req, timeout=10).read()
    except Exception as exc:  # noqa: BLE001
        log(f"ntfy publish failed: {exc}")


def ntfy_stop_requested(topic: str) -> bool:
    try:
        body = http_get(f"https://ntfy.sh/{topic}/json?poll=1&since={START_TS}", timeout=10)
    except Exception:  # noqa: BLE001
        return False
    for line in body.splitlines():
        try:
            if json.loads(line).get("message", "").strip().lower() == "stop":
                return True
        except ValueError:
            continue
    return False


def wait_http_ready(url: str, proc: subprocess.Popen, timeout_s: int, log_file: str | None = None) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if proc.poll() is not None:
            tail = open(log_file).read()[-4000:] if log_file and os.path.exists(log_file) else ""
            raise RuntimeError(f"server exited early (code {proc.returncode}):\n{tail}")
        try:
            http_get(url, timeout=3)
            return
        except Exception:  # noqa: BLE001
            time.sleep(5)
    tail = open(log_file).read()[-4000:] if log_file and os.path.exists(log_file) else ""
    raise RuntimeError(f"server not ready after {timeout_s}s:\n{tail}")


def start_tunnel(port: int) -> str:
    binary = f"{WORKDIR}/cloudflared"
    if not os.path.exists(binary):
        sh(f"wget -q -O {binary} https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 && chmod +x {binary}")
    proc = subprocess.Popen(
        [binary, "tunnel", "--url", f"http://127.0.0.1:{port}", "--no-autoupdate"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    pattern = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
    url = None
    deadline = time.time() + 120
    while time.time() < deadline and url is None:
        line = proc.stdout.readline()
        if not line:
            if proc.poll() is not None:
                raise RuntimeError("cloudflared exited before giving a URL")
            continue
        match = pattern.search(line)
        if match:
            url = match.group(0)
    if url is None:
        raise RuntimeError("cloudflared did not print a tunnel URL in time")
    # keep draining output so the pipe never blocks the tunnel
    threading.Thread(target=lambda: [None for _ in proc.stdout], daemon=True).start()
    # the hostname needs a few seconds to resolve publicly
    time.sleep(8)
    return url


def serve_forever(public_url: str, server_alive, last_activity) -> None:
    """Blocks until a stop condition. last_activity() -> unix time of the last request."""
    ntfy_publish(CONFIG["ntfy_topic"], public_url)
    log(f"published {public_url} to ntfy topic (service={CONFIG['service']})")
    max_s = float(CONFIG["max_hours"]) * 3600
    idle_s = float(CONFIG["idle_minutes"]) * 60
    last_publish = time.time()
    while True:
        time.sleep(30)
        now = time.time()
        if not server_alive():
            raise RuntimeError("server process died")
        if ntfy_stop_requested(CONFIG["ctl_topic"]):
            log("stop requested via control topic")
            break
        if now - START_TS > max_s:
            log(f"max_hours={CONFIG['max_hours']} reached")
            break
        if idle_s > 0 and now - max(last_activity(), START_TS) > idle_s:
            log(f"idle for {CONFIG['idle_minutes']} min")
            break
        if now - last_publish > 300:
            ntfy_publish(CONFIG["ntfy_topic"], public_url)
            last_publish = now
    ntfy_publish(CONFIG["ntfy_topic"], "offline")
    log("shutting down")


# ---- service body ----
