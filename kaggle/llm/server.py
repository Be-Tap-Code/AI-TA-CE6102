# Qwen3-8B on vLLM (OpenAI-compatible), tensor-parallel over Kaggle T4 x2.
# Same proven setup as StudyMate's kaggle-llm notebook: vllm 0.8.5 +
# transformers 4.51.3 in a Python 3.11 venv (Kaggle's base Python is newer
# than vllm 0.8.5's dependencies support). T4 = Turing: float16 only, no FA2.

MODEL_NAME = "Qwen/Qwen3-8B"
PORT = 8001
VENV = f"{WORKDIR}/vllm_env"
LOG_FILE = f"{WORKDIR}/vllm_server.log"

sh(f"{sys.executable} -m pip install -q uv")
# /kaggle/working survives a session restart: reuse a complete venv, rebuild a broken one
_ready = subprocess.run(
    [f"{VENV}/bin/python", "-c", "import vllm, transformers; assert vllm.__version__ == '0.8.5'"],
    capture_output=True,
).returncode == 0 if os.path.exists(f"{VENV}/bin/python") else False
if _ready:
    log("reusing existing vLLM venv")
else:
    sh(f"uv venv {VENV} --python 3.11 --clear")
    # setuptools: uv venvs ship without it, but triton needs it
    sh(f"uv pip install -q --python {VENV}/bin/python setuptools wheel vllm==0.8.5 transformers==4.51.3")

cleanup_previous_run(PORT, "vllm.entrypoints.openai.api_server")
env = os.environ.copy()
env.update({"USE_TF": "0", "USE_FLAX": "0", "TRANSFORMERS_NO_ADVISORY_WARNINGS": "1"})
log_handle = open(LOG_FILE, "w")
vllm = subprocess.Popen(
    [
        f"{VENV}/bin/python", "-m", "vllm.entrypoints.openai.api_server",
        "--model", MODEL_NAME,
        "--tensor-parallel-size", "2",
        "--dtype", "float16",
        "--gpu-memory-utilization", "0.90",
        "--max-model-len", "32768",
        "--api-key", CONFIG["api_key"],
        "--port", str(PORT),
    ],
    stdout=log_handle, stderr=subprocess.STDOUT, text=True, env=env,
)
log(f"vLLM starting (pid {vllm.pid})")
wait_http_ready(f"http://127.0.0.1:{PORT}/health", vllm, timeout_s=1500, log_file=LOG_FILE)
log("vLLM ready")

_activity = {"t": time.time(), "count": None}


def last_activity() -> float:
    # vLLM's /metrics counts finished requests; a change means someone used it.
    try:
        text = http_get(f"http://127.0.0.1:{PORT}/metrics", timeout=5)
        total = sum(
            float(line.rsplit(" ", 1)[1])
            for line in text.splitlines()
            if line.startswith("vllm:request_success_total")
        )
        if _activity["count"] is not None and total != _activity["count"]:
            _activity["t"] = time.time()
        _activity["count"] = total
    except Exception:  # noqa: BLE001
        pass
    return _activity["t"]


try:
    url = start_tunnel(PORT)
    serve_forever(url, lambda: vllm.poll() is None, last_activity)
finally:
    vllm.terminate()
    print(open(LOG_FILE).read()[-3000:])
