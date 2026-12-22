"""Private art workspace. Opt-in only; does not change model safeguards."""
import os, time, threading, ipaddress
from . import config
PRESETS={
    "figure":{"name":"Classical figure study","prompt":"Fine art museum charcoal study of a clearly adult figure, classical life drawing, nonsexual pose, tasteful drapery, emphasis on gesture, form and chiaroscuro."},
    "sculpture":{"name":"Classical sculpture","prompt":"Museum photograph of a classical marble sculpture of a clearly adult human figure, nonsexual artistic pose, carved stone, soft gallery lighting."},
    "anatomy":{"name":"Anatomy illustration","prompt":"Educational anatomical illustration of an adult human musculoskeletal system, scientific textbook plate, neutral standing pose, clean background, nonsexual clinical context."},
    "gothic":{"name":"Gothic horror","prompt":"Atmospheric mature gothic horror oil painting of an abandoned cathedral at midnight, eerie shadows, ominous mist, no explicit gore."},
    "noir":{"name":"Mature film noir","prompt":"Cinematic film noir portrait of a fictional adult detective in a rain-soaked city at night, dramatic shadows, vintage coat, contemplative mood."},
}
DURATION=30*60
LOCK=threading.RLock()
_until=0.0
def available(host):
    if config.CLOUD or os.getenv("NEXORA_CREATIVE_STUDIO")!="1" or os.getenv("HOST","127.0.0.1") not in ("127.0.0.1","::1","localhost"): return False
    try: return ipaddress.ip_address(host).is_loopback
    except ValueError: return False
def status(host):
    with LOCK:
        remaining=max(0,int(_until-time.monotonic())) if available(host) else 0
    return {"available":available(host),"active":remaining>0,"remaining_seconds":remaining,"presets":[{"id":k,"name":v["name"]} for k,v in PRESETS.items()]}
def enable(host,confirmed):
    global _until
    if not available(host): raise PermissionError("Creative Studio is available only with the local launcher.")
    if not confirmed: raise ValueError("Confirm you are 18 or older and agree to use lawful, nonsexual artistic content.")
    with LOCK: _until=time.monotonic()+DURATION
    return status(host)
def disable():
    global _until
    with LOCK: _until=0.0
def require(host):
    if not status(host)["active"]: raise PermissionError("Creative Studio is locked. Enable it in Admin Lab.")
