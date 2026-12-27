import os
import tempfile

# Isolate DB and log before any app module reads settings.
_tmp = tempfile.mkdtemp(prefix="aita_test_")
os.environ["AITA_DATABASE_PATH"] = os.path.join(_tmp, "test.db")
os.environ["AITA_LOG_DIR"] = os.path.join(_tmp, "logs")
os.environ["AITA_CRITIC_ENABLED"] = "false"  # critic/rewriter calls a remote judge; tests enable it with fakes
os.environ["AITA_OLLAMA_WARMUP"] = "false"  # no model loading in tests
