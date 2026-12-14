# bge-m3 embeddings + bge-reranker-v2-m3 behind FastAPI (from StudyMate's
# kaggle-embed notebook), plus bearer-key auth and an activity clock.
#
# POST /embed  {"texts": [...]}            -> {"vectors": [[...]], "model": ...}
# POST /rerank {"query": "...", "texts": [...]} -> {"scores": [...], "model": ...}
# Vectors are L2-normalised (cosine == dot product).

PORT = 8000
sh(f"{sys.executable} -m pip install -q sentence-transformers fastapi 'uvicorn[standard]'")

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

LOG_FILE = f"{WORKDIR}/embed_server.log"
cleanup_previous_run(PORT, "uvicorn embed_server:app")
env = os.environ.copy()
env.update({"AITA_API_KEY": CONFIG["api_key"], "USE_TF": "0", "USE_FLAX": "0"})
server = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "embed_server:app", "--host", "127.0.0.1", "--port", str(PORT)],
    cwd=WORKDIR, stdout=open(LOG_FILE, "w"), stderr=subprocess.STDOUT, env=env,
)
wait_http_ready(f"http://127.0.0.1:{PORT}/health", server, timeout_s=900, log_file=LOG_FILE)
log("embed server ready")


def last_activity() -> float:
    try:
        return float(json.loads(http_get(f"http://127.0.0.1:{PORT}/activity"))["t"])
    except Exception:  # noqa: BLE001
        return 0.0


try:
    url = start_tunnel(PORT)
    serve_forever(url, lambda: server.poll() is None, last_activity)
finally:
    server.terminate()
    print(open(LOG_FILE).read()[-3000:])
