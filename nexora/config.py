from pathlib import Path
import os, secrets
for _k,_v in list(os.environ.items()):
    if _k.startswith("AETHER_"):
        os.environ["NEXORA_"+_k[7:]]=_v
VERSION = "4.21.1"
PROFILE = os.getenv("NEXORA_PROFILE", "local").lower()
if PROFILE not in {"local", "cloud"}: raise RuntimeError("AETHER_PROFILE must be local or cloud")
CLOUD = PROFILE == "cloud"
STORAGE_MODE = os.getenv("NEXORA_STORAGE_MODE", "ephemeral" if CLOUD else "local")
BACKGROUND_RESEARCH = os.getenv("NEXORA_BACKGROUND_RESEARCH", "0" if CLOUD else "1") == "1"
ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.getenv("NEXORA_DATA", str(ROOT / "data"))).resolve()
DATA.mkdir(parents=True, exist_ok=True)
IMAGES = DATA / "images"
IMAGES.mkdir(exist_ok=True)
def secret():
    value = os.getenv("NEXORA_PASSWORD")
    if value:
        if len(value) < 12: raise RuntimeError("NEXORA_PASSWORD must have at least 12 characters")
        return value
    if CLOUD: raise RuntimeError("Set AETHER_PASSWORD in the cloud environment (at least 12 characters).")
    p = DATA / "password.txt"
    if not p.exists():
        p.write_text(secrets.token_urlsafe(24), encoding="utf-8")
        try: p.chmod(0o600)
        except OSError: pass
    return p.read_text().strip()
PASSWORD = secret()
PROVIDER = os.getenv("NEXORA_PROVIDER", "openrouter" if CLOUD else "ollama")
AI_POLICY=os.getenv("NEXORA_AI_POLICY","compatible").strip().lower()
if AI_POLICY not in {"compatible","independent"}:raise RuntimeError("AETHER_AI_POLICY must be compatible or independent")
if PROVIDER not in {"native","ollama","openrouter","browser","independent"}:raise RuntimeError("Unknown AETHER_PROVIDER")
if CLOUD and PROVIDER not in {"openrouter","browser","independent"}:raise RuntimeError("Cloud profile requires openrouter, browser or independent inference")
MODEL = os.getenv("NEXORA_MODEL", "qwen2.5:7b" if PROVIDER=="ollama" else "qwen-1.5b" if PROVIDER=="native" else "aiden-local" if PROVIDER=="independent" else "openrouter/free" if PROVIDER=="openrouter" and CLOUD else "")
if PROVIDER == "browser": MODEL = "browser-session"
if PROVIDER == "independent": MODEL = os.getenv("NEXORA_ENGINE_MODEL", "aiden-local")
OLLAMA = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
ONLINE = os.getenv("NEXORA_WEB", "1") == "1"
INTERVAL = max(60, int(os.getenv("NEXORA_RESEARCH_SECONDS", "900")))
IMAGE_ENABLED = not CLOUD and os.getenv("NEXORA_IMAGES", "0") == "1"
