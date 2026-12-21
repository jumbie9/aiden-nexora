"""Local image studio; no uploaded prompts or hosted inference fallback."""
import json, os, re, secrets, subprocess, sys, threading, uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, Field, model_validator
from . import config, engine, store, cloud_image, runtime_mode

MODELS={
    "turbo":{"name":"SDXL Turbo","repo":"stabilityai/sdxl-turbo","license":"https://huggingface.co/stabilityai/sdxl-turbo","steps":4,"guidance":0.0},
    "sdxl":{"name":"Stable Diffusion XL Base","repo":"stabilityai/stable-diffusion-xl-base-1.0","license":"https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0","steps":25,"guidance":5.0},
}
PRIVATE=config.DATA/"private_art"
PRIVATE.mkdir(exist_ok=True)
CACHE=config.DATA/"image_models"
LORAS=config.DATA/"loras"
CACHE.mkdir(exist_ok=True); LORAS.mkdir(exist_ok=True)
ID=re.compile(r"[a-f0-9]{32}")
LORA=re.compile(r"[A-Za-z0-9][A-Za-z0-9_. -]{0,100}\.safetensors",re.I)
LOCK=threading.RLock()
JOBS={}
class ImageRequest(BaseModel):
    prompt:str=Field(min_length=1,max_length=2000)
    model:Literal["turbo","sdxl"]="turbo"
    negative:str=Field(default="",max_length=1000)
    width:int=Field(default=512,ge=512,le=1024)
    height:int=Field(default=512,ge=512,le=1024)
    steps:int|None=Field(default=None,ge=1,le=40)
    guidance:float|None=Field(default=None,ge=0,le=12,allow_inf_nan=False)
    seed:int|None=Field(default=None,ge=0,le=4294967295)
    source_id:str|None=None
    strength:float=Field(default=.65,ge=.1,le=1,allow_inf_nan=False)
    lora:str|None=None
    lora_scale:float=Field(default=.8,ge=0,le=1.5,allow_inf_nan=False)
    @model_validator(mode="after")
    def validate_settings(self):
        if not self.prompt.strip(): raise ValueError("Enter a prompt")
        if self.width%64 or self.height%64 or self.width*self.height>1024*1024: raise ValueError("Use 64-pixel increments up to 1024×1024")
        self.steps=self.steps or MODELS[self.model]["steps"]
        self.guidance=MODELS[self.model]["guidance"] if self.guidance is None else self.guidance
        if self.model=="turbo":
            if (self.width,self.height)!=(512,512) or self.steps>8 or self.guidance!=0 or self.negative.strip() or self.lora:
                raise ValueError("Turbo: 512×512, 1–8 steps, guidance 0, no negative prompt or LoRA. Use SDXL Base for those controls.")
        if self.source_id and self.steps*self.strength<1: raise ValueError("Editing requires steps × strength ≥ 1")
        if self.source_id and not ID.fullmatch(self.source_id): raise ValueError("Invalid source image ID")
        if self.lora and not LORA.fullmatch(self.lora): raise ValueError("Invalid LoRA name")
        return self

def offline(): return os.getenv("NEXORA_IMAGE_OFFLINE")=="1" or store.setting("image_offline",False)
def loras(): return sorted(p.name for p in LORAS.iterdir() if p.is_file() and not p.is_symlink() and LORA.fullmatch(p.name))
def cached(key): return (CACHE/key/"model_index.json").is_file()
def gpu():
    try:
        p=subprocess.run(["nvidia-smi","--query-gpu=name,memory.total,memory.used,temperature.gpu","--format=csv,noheader,nounits"],capture_output=True,text=True,timeout=5,check=True)
        return [{"name":a.strip(),"total_mib":int(b),"used_mib":int(c),"temperature_c":int(d)} for a,b,c,d in (line.split(",") for line in p.stdout.splitlines())]
    except (OSError,ValueError,subprocess.SubprocessError): return []
def status():
    return {"enabled":config.IMAGE_ENABLED,"cloud_enabled":runtime_mode.cloud_images_allowed() and cloud_image.available() and not offline(),"cloud_configured":cloud_image.configured(),"cloud_provider":cloud_image.provider(),"cloud_model":cloud_image.model(),"offline":offline(),"offline_forced":os.getenv("NEXORA_IMAGE_OFFLINE")=="1","chat_model":store.setting("chat_image_model","turbo"),"models":[{"id":k,**v,"cached":cached(k)} for k,v in MODELS.items()],"loras":loras(),"gpu":gpu()}
def history(private=False):
    folder=PRIVATE if private else config.IMAGES
    prefix="/api/studio/private/image/" if private else "/api/images/"
    entries=[]
    for p in sorted(folder.glob("*.png"),key=lambda p:p.stat().st_mtime,reverse=True)[:100]:
        if not ID.fullmatch(p.stem) or p.is_symlink(): continue
        rec={"id":p.stem,"url":prefix+p.name,"prompt":"Earlier image","created":datetime.fromtimestamp(p.stat().st_mtime,timezone.utc).isoformat()}
        try:
            meta=json.loads(p.with_suffix(".json").read_text(encoding="utf-8"))
            rec.update({k:meta[k] for k in ("prompt","model","created","seed","width","height","source_id") if k in meta})
        except (OSError,ValueError,TypeError): pass
        entries.append(rec)
    return entries

def options(req):
    args=req.model_dump(); args["seed"]=req.seed if req.seed is not None else secrets.randbits(32)
    args["repo"]=MODELS[req.model]["repo"]; args["cache"]=str(CACHE/req.model); args["offline"]=offline()
    if args["source_id"]:
        p=config.IMAGES/(args["source_id"]+".png")
        if not p.is_file() or p.is_symlink(): raise ValueError("Source image not found")
        args["source"]=str(p)
    if args["lora"]:
        if args["lora"] not in loras(): raise ValueError("LoRA not found in local folder")
        args["lora_path"]=str(LORAS/args["lora"])
    return args

def run_worker(args):
    env=os.environ.copy()
    if args.get("offline"):
        env["HF_HUB_OFFLINE"]="1"; env["TRANSFORMERS_OFFLINE"]="1"
    # Use stdin instead of command line arguments so prompts are not visible in process listings.
    with engine.GPU_LOCK:
        result=subprocess.run([sys.executable,str(config.ROOT/"tools/generate_image.py")],input=json.dumps(args),text=True,capture_output=True,timeout=1800,env=env)
    if result.returncode:
        store.log("image worker error", "exit "+str(result.returncode))
        # Keep useful installer diagnostics locally; do not include prompts or keys.
        raise RuntimeError("Worker failed. Check CUDA, disk space, model access and compatible LoRA. Run GPU diagnostics in setup guide.")
def generate(args):
    ident=uuid.uuid4().hex; private=bool(args.get("private")); dest=(PRIVATE if private else config.IMAGES)/(ident+".png")
    try:
        run_worker({**args,"action":"generate","output":str(dest)})
        if not dest.is_file() or dest.stat().st_size<8: raise RuntimeError("Worker did not produce an image")
        with dest.open("rb") as f:
            if f.read(8)!=b"\x89PNG\r\n\x1a\n": raise RuntimeError("Invalid PNG")
        meta={k:args[k] for k in ("prompt","model","seed","width","height","steps","guidance","negative","source_id","strength","lora","lora_scale")}
        meta.update({"id":ident,"created":datetime.now(timezone.utc).isoformat(),"url":("/api/studio/private/image/" if private else "/api/images/")+dest.name})
        tmp=dest.with_suffix(".tmp"); tmp.write_text(json.dumps(meta,ensure_ascii=False),encoding="utf-8"); tmp.replace(dest.with_suffix(".json"))
        store.log("image","Generated local private artwork" if private else "Generated locally: "+args["model"])
        return meta
    except Exception:
        dest.unlink(missing_ok=True); dest.with_suffix(".tmp").unlink(missing_ok=True); raise

def background(ident,action,args):
    try:
        if action=="download":
            run_worker({**args,"action":"download"})
            if not cached(args["model"]): raise RuntimeError("Download incomplete")
            result={"model":args["model"],"cached":True}
        elif action=="cloud":result=cloud_image.generate(args["prompt"])
        else: result=generate(args)
        update={"status":"done","result":result}
    except Exception as e:
        update={"status":"failed","error":str(e)[:300] if isinstance(e,RuntimeError) else "Local image operation failed. Check GPU and installation."}
    with LOCK: JOBS[ident].update(update)

def start(action,args):
    if action=="cloud":
        if not runtime_mode.cloud_images_allowed():raise RuntimeError("Local inference mode blocks cloud image generation.")
        if args.get("private"):raise RuntimeError("Private Studio cannot use cloud providers.")
        if offline():raise RuntimeError("Cloud generation disabled in offline image mode.")
        if not cloud_image.available():raise RuntimeError("Cloud image generation not configured. See CLOUD_IMAGE_SETUP.md.")
    elif not config.IMAGE_ENABLED: raise RuntimeError("Local image worker disabled. On Render configure cloud images; on your laptop run start_with_images.bat.")
    with LOCK:
        if any(j["status"]=="running" for j in JOBS.values()): raise RuntimeError("Another image operation is running")
        while len(JOBS)>=30: JOBS.pop(next(iter(JOBS)))
        ident=uuid.uuid4().hex
        JOBS[ident]={"id":ident,"status":"running","action":action,"private":bool(args.get("private"))}
        threading.Thread(target=background,args=(ident,action,args),daemon=True).start()
        return dict(JOBS[ident])
def download(key):
    if key not in MODELS: raise ValueError("Unknown model")
    if offline(): raise ValueError("Turn off image offline mode to download model files")
    return start("download",{"model":key,"repo":MODELS[key]["repo"],"cache":str(CACHE/key),"offline":False})
def job(ident):
    with LOCK: return dict(JOBS[ident]) if ident in JOBS else None
