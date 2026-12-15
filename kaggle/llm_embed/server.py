# ONE Kaggle session (T4 x2) serving both:
#   :8001 vLLM Qwen3-8B (TP=2, gpu-mem 0.70, 16k ctx)  -> ntfy topic CONFIG["topics"]["8001"] (judge LLM)
#   :8000 bge-m3 (cuda:0) + bge-reranker-v2-m3 (cuda:1) -> ntfy topic CONFIG["topics"]["8000"] (embeddings)
# vLLM starts first so it claims its GPU memory; the embedder starts after it is ready.

MODEL_NAME = "Qwen/Qwen3-8B"
LLM_PORT = 8001
EMBED_PORT = 8000
VENV = f"{WORKDIR}/vllm_env"
LLM_LOG = f"{WORKDIR}/vllm_server.log"
EMBED_LOG = f"{WORKDIR}/embed_server.log"

sh(f"{sys.executable} -m pip install -q uv")
sh(f"{sys.executable} -m pip install -q sentence-transformers fastapi 'uvicorn[standard]'")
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

# clean BOTH previous servers before starting anything (no tunnel/vLLM is running yet)
cleanup_previous_run(LLM_PORT, "vllm.entrypoints.openai.api_server")
cleanup_previous_run(EMBED_PORT, "uvicorn embed_server:app")

env = os.environ.copy()
env.update({"USE_TF": "0", "USE_FLAX": "0", "TRANSFORMERS_NO_ADVISORY_WARNINGS": "1"})
vllm = subprocess.Popen(
    [
        f"{VENV}/bin/python", "-m", "vllm.entrypoints.openai.api_server",
        "--model", MODEL_NAME,
        "--tensor-parallel-size", "2",
        "--dtype", "float16",
        "--gpu-memory-utilization", "0.70",
        "--max-model-len", "16384",
        "--api-key", CONFIG["api_key"],
        "--port", str(LLM_PORT),
    ],
    stdout=open(LLM_LOG, "w"), stderr=subprocess.STDOUT, text=True, env=env,
)
log(f"vLLM starting (pid {vllm.pid})")
wait_http_ready(f"http://127.0.0.1:{LLM_PORT}/health", vllm, timeout_s=1500, log_file=LLM_LOG)
log("vLLM ready")

SERVER_CODE = r'''
import os, threading, time
import torch
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel
from sentence_transformers import CrossEncoder, SentenceTransformer

MODEL_NAME = "BAAI/bge-m3"
RERANK_MODEL_NAME = "BAAI/bge-reranker-v2-m3"
EMBED_BATCH_SIZE = 128
RERANK_BATCH_SIZE = 32
MAX_TOKENS = 1024
API_KEY = os.environ["AITA_API_KEY"]
LAST_ACTIVITY = {"t": 0.0}

app = FastAPI(title="AITA embedding server")
_gpu_count = torch.cuda.device_count()
_embed_device = "cuda:0" if _gpu_count >= 1 else "cpu"
_rerank_device = "cuda:1" if _gpu_count >= 2 else _embed_device

model = SentenceTransformer(MODEL_NAME, device=_embed_device)
if _gpu_count >= 1:
    model.half()
model.max_seq_length = MAX_TOKENS
_embed_lock = threading.Lock()
_rerank_lock = threading.Lock()
try:
    reranker = CrossEncoder(RERANK_MODEL_NAME, device=_rerank_device, max_length=MAX_TOKENS)
    if _gpu_count >= 1:
        reranker.model.half()
except Exception as exc:
    print(f"Reranker unavailable: {exc}")
    reranker = None


def _auth(authorization: str = Header(default="")):
    if authorization != f"Bearer {API_KEY}":
        raise HTTPException(status_code=401, detail="bad api key")
    LAST_ACTIVITY["t"] = time.time()


def _with_oom_backoff(run, batch_size):
    while True:
        try:
            return run(batch_size)
        except torch.cuda.OutOfMemoryError:
            torch.cuda.empty_cache()
            if batch_size <= 4:
                raise
            batch_size //= 2


class EmbedRequest(BaseModel):
    texts: list[str]


class RerankRequest(BaseModel):
    query: str
    texts: list[str]


@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL_NAME,
            "reranker": RERANK_MODEL_NAME if reranker is not None else None}


@app.get("/activity")
def activity():
    return {"t": LAST_ACTIVITY["t"]}


@app.post("/embed", dependencies=[Depends(_auth)])
def embed(request: EmbedRequest):
    with _embed_lock:
        vectors = _with_oom_backoff(
            lambda bs: model.encode(request.texts, batch_size=bs, normalize_embeddings=True,
                                    convert_to_numpy=True, show_progress_bar=False),
            EMBED_BATCH_SIZE,
        )
    return {"vectors": vectors.astype("float32").tolist(), "model": MODEL_NAME}


@app.post("/rerank", dependencies=[Depends(_auth)])
def rerank(request: RerankRequest):
    if reranker is None:
        raise HTTPException(status_code=503, detail="Reranker not loaded")
    pairs = [(request.query, t) for t in request.texts]
    with _rerank_lock:
        scores = _with_oom_backoff(
            lambda bs: reranker.predict(pairs, batch_size=bs, show_progress_bar=False),
            RERANK_BATCH_SIZE,
        )
    return {"scores": [float(s) for s in scores], "model": RERANK_MODEL_NAME}
'''

with open(f"{WORKDIR}/embed_server.py", "w") as f:
    f.write(SERVER_CODE)

env = os.environ.copy()
env.update({"AITA_API_KEY": CONFIG["api_key"], "USE_TF": "0", "USE_FLAX": "0"})
server = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "embed_server:app", "--host", "127.0.0.1", "--port", str(EMBED_PORT)],
    cwd=WORKDIR, stdout=open(EMBED_LOG, "w"), stderr=subprocess.STDOUT, env=env,
)
try:
    wait_http_ready(f"http://127.0.0.1:{EMBED_PORT}/health", server, timeout_s=900, log_file=EMBED_LOG)
    log("embed server ready")
except Exception:
    vllm.terminate()
    raise

_activity = {"t": time.time(), "count": None}


def llm_activity() -> float:
    # vLLM's /metrics counts finished requests; a change means someone used it.
    try:
        text = http_get(f"http://127.0.0.1:{LLM_PORT}/metrics", timeout=5)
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


def embed_activity() -> float:
    try:
        return float(json.loads(http_get(f"http://127.0.0.1:{EMBED_PORT}/activity"))["t"])
    except Exception:  # noqa: BLE001
        return 0.0


try:
    start_tunnel(LLM_PORT)
    start_tunnel(EMBED_PORT)
    serve_forever(
        TUNNELS[LLM_PORT]["url"],
        lambda: vllm.poll() is None and server.poll() is None,
        lambda: max(llm_activity(), embed_activity()),
        targets=[(LLM_PORT, CONFIG["topics"][str(LLM_PORT)]), (EMBED_PORT, CONFIG["topics"][str(EMBED_PORT)])],
    )
finally:
    vllm.terminate()
    server.terminate()
    print(open(LLM_LOG).read()[-2000:])
    print(open(EMBED_LOG).read()[-2000:])
