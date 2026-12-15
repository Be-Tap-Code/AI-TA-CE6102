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


def _port_in_use(port: int) -> bool:
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(("127.0.0.1", port)) == 0


def cleanup_previous_run(port: int, process_pattern: str) -> None:
    """Re-running the notebook in the same interactive session leaves the
    previous server (and tunnel) alive: it keeps the port -- and for vLLM the
    GPU memory -- so the new server cannot start. Kill them first."""
    for pattern in (process_pattern, "cloudflared tunnel", "nokey@localhost.run"):
        subprocess.run(["pkill", "-f", pattern], capture_output=True)
    deadline = time.time() + 60
    while _port_in_use(port) and time.time() < deadline:
        time.sleep(2)
    if _port_in_use(port):
        raise RuntimeError(f"port {port} is still in use; restart the session (Run > Restart) and run again")
    time.sleep(5)  # let the driver release GPU memory of killed processes
    log(f"port {port} free, previous run cleaned up")


def _tail(log_file: str | None) -> str:
    return open(log_file).read()[-4000:] if log_file and os.path.exists(log_file) else ""


def wait_http_ready(url: str, proc: subprocess.Popen, timeout_s: int, log_file: str | None = None) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"server exited early (code {proc.returncode}):\n{_tail(log_file)}")
        try:
            http_get(url, timeout=3)
        except Exception:  # noqa: BLE001
            time.sleep(5)
            if log_file and int(time.time() - deadline + timeout_s) % 60 < 5:
                last = [l for l in _tail(log_file).splitlines() if l.strip()][-1:]
                log(f"still starting... {last[0][:160] if last else ''}")
            continue
        # a stale server on the same port would also answer: make sure OUR process is the one alive
        time.sleep(3)
        if proc.poll() is not None:
            raise RuntimeError(f"server exited right after start (port already in use?):\n{_tail(log_file)}")
        return
    raise RuntimeError(f"server not ready after {timeout_s}s:\n{_tail(log_file)}")


TUNNEL: dict = {"proc": None, "port": None, "url": None}


def _open(cmd: list[str], pattern: str, timeout_s: int = 90) -> tuple[str | None, subprocess.Popen, list[str]]:
    """Starts a tunnel process and waits for its public URL in the output."""
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True)
    regex, out, deadline = re.compile(pattern), [], time.time() + timeout_s
    while time.time() < deadline:
        line = proc.stdout.readline()
        if not line:
            if proc.poll() is not None:
                break
            continue
        out.append(line.rstrip())
        match = regex.search(line)
        if match:
            # keep draining output so the pipe never blocks the tunnel
            threading.Thread(target=lambda: [None for _ in proc.stdout], daemon=True).start()
            return match.group(0), proc, out
    proc.kill()
    return None, proc, out


def _cloudflared(port: int):
    binary = f"{WORKDIR}/cloudflared"
    if not os.path.exists(binary):
        sh(f"wget -q -O {binary} https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 && chmod +x {binary}")
    for attempt in range(3):
        # http2 instead of QUIC: UDP 7844 may be blocked
        url, proc, out = _open(
            [binary, "tunnel", "--url", f"http://127.0.0.1:{port}", "--no-autoupdate", "--protocol", "http2"],
            r"https://[a-z0-9-]+\.trycloudflare\.com",
        )
        if url:
            return url, proc
        log(f"cloudflared attempt {attempt + 1} failed:\n" + "\n".join(out[-12:]))
        time.sleep(10 * (attempt + 1))
    return None, None


def _localhost_run(port: int):
    """Fallback without any account: ssh reverse tunnel to localhost.run."""
    if subprocess.run("which ssh", shell=True, capture_output=True).returncode != 0:
        sh("apt-get -qq update && apt-get -qq install -y openssh-client")
    url, proc, out = _open(
        ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null", "-o", "ServerAliveInterval=30",
         "-o", "ExitOnForwardFailure=yes", "-R", f"80:127.0.0.1:{port}", "nokey@localhost.run"],
        r"https://[a-z0-9-]+\.(lhr\.life|localhost\.run)",
    )
    if not url:
        log("localhost.run failed:\n" + "\n".join(out[-12:]))
    return url, proc


def _wait_public(url: str, timeout_s: int = 120) -> None:
    """Publish only once the URL works end to end. Clients that query DNS
    before the new hostname exists get NXDOMAIN and cache it (Windows: minutes),
    which shows up as 'getaddrinfo failed'."""
    import socket

    host = url.split("//", 1)[1].split("/", 1)[0]
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            socket.gethostbyname(host)
            http_get(f"{url}/health", timeout=10)
            time.sleep(5)  # small margin for other resolvers
            log("public URL reachable")
            return
        except Exception:  # noqa: BLE001
            time.sleep(5)
    log("public URL not confirmed reachable yet; publishing anyway")


TUNNELS: dict = {}  # port -> {"proc": Popen, "url": str}


def start_tunnel(port: int) -> str:
    for opener in (_cloudflared, _localhost_run):
        url, proc = opener(port)
        if url:
            TUNNEL.update(proc=proc, port=port, url=url)  # last opened (single-tunnel services)
            TUNNELS[port] = {"proc": proc, "url": url}
            log(f"tunnel up via {opener.__name__.strip('_')} (port {port}): {url}")
            _wait_public(url)
            return url
    raise RuntimeError("no tunnel could be opened (see the log above)")


def serve_forever(public_url: str, server_alive, last_activity, targets: list | None = None) -> None:
    """Blocks until a stop condition. last_activity() -> unix time of the last request.

    targets: optional [(port, ntfy_topic), ...] for services with several tunnels
    (start_tunnel() must already have been called for every port). Default: the
    single tunnel, published to CONFIG["ntfy_topic"]."""
    if targets is None:
        targets = [(TUNNEL["port"], CONFIG["ntfy_topic"])]
        TUNNELS.setdefault(TUNNEL["port"], {"proc": TUNNEL["proc"], "url": public_url})
    topics = {int(port): topic for port, topic in targets}

    def publish_all() -> None:
        for port, topic in topics.items():
            ntfy_publish(topic, TUNNELS[port]["url"])

    publish_all()
    log(f"published {[(p, TUNNELS[p]['url']) for p in topics]} to ntfy (service={CONFIG['service']})")
    max_s = float(CONFIG["max_hours"]) * 3600
    idle_s = float(CONFIG["idle_minutes"]) * 60
    last_publish = time.time()
    while True:
        time.sleep(30)
        now = time.time()
        if not server_alive():
            raise RuntimeError("server process died")
        for port, topic in topics.items():
            proc = TUNNELS[port]["proc"]
            if proc is not None and proc.poll() is not None:
                log(f"tunnel for port {port} died, reopening")
                start_tunnel(port)
                ntfy_publish(topic, TUNNELS[port]["url"])
                last_publish = now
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
            publish_all()
            last_publish = now
    for topic in topics.values():
        ntfy_publish(topic, "offline")
    log("shutting down")


# ---- service body ----
