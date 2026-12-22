"""Select configured inference backends; never silently fall back across trust boundaries."""
import os
from urllib.parse import urlsplit
from . import config,preferences
def options():
    u=urlsplit(config.OLLAMA)
    loopback=u.scheme in ("http","https") and u.hostname in ("127.0.0.1","::1","localhost") and not u.username and not u.password
    local=not config.CLOUD and (config.PROVIDER=="native" or config.PROVIDER=="ollama" and loopback)
    cloud=bool(os.getenv("OPENROUTER_API_KEY","").strip() and cloud_model())
    return {"configured":True,"local":local,"cloud":cloud}
def cloud_model():
    return (os.getenv("NEXORA_CLOUD_MODEL","").strip() or (config.MODEL if config.PROVIDER=="openrouter" else "openrouter/free"))
def selected():return preferences.get()["inference_mode"]
def resolve():
    mode=selected()
    if mode=="configured":return config.PROVIDER,config.MODEL
    if not options()[mode]:raise ValueError("Selected "+mode+" inference is unavailable on this host. Configure that backend or switch modes in Settings. No fallback was used.")
    return ("openrouter",cloud_model()) if mode=="cloud" else (config.PROVIDER,config.MODEL)
def status():
    try:p,m=resolve()
    except ValueError:p,m="unavailable",""
    return {"selected":selected(),"options":options(),"provider":p,"model":m,"host":config.PROFILE}
def cloud_images_allowed():return selected()!="local"
def local_images_selected():return selected()!="cloud" and config.IMAGE_ENABLED
