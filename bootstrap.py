"""One guided installer/launcher. Native host Python, no VM and no Ollama."""
import argparse,hashlib,json,os,platform,shutil,subprocess,sys,webbrowser,threading,venv,zipfile
from pathlib import Path
from portable_ops import session_lock,model_files,create_backup,restore_backup

ROOT=Path(__file__).resolve().parent
DATA=ROOT/"data"
STATE=DATA/"portable_settings.json"
def fingerprint():
    # A venv is not relocatable: create separate native caches per host/OS/path.
    identity="|".join([platform.system(),platform.machine(),platform.node(),str(ROOT),str(Path(sys.executable).resolve()),str(sys.version_info[:3])])
    return hashlib.sha256(identity.encode()).hexdigest()[:16]
def env_path(host_cache=False):
    if host_cache:
        base=Path(os.getenv("LOCALAPPDATA",str(Path.home()/".cache")))/"AidenAether"/"runtimes"
    else:base=ROOT/".runtimes"
    return base/(platform.system().lower()+"-"+platform.machine().lower()+"-"+fingerprint())
def executable(env):
    return env/("Scripts/python.exe" if os.name=="nt" else "bin/python")
def has_nvidia():
    path=shutil.which("nvidia-smi")
    if not path:return False
    try:return subprocess.run([path,"-L"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=7).returncode==0
    except (OSError,subprocess.TimeoutExpired):return False
def torch_command(py):
    args=[str(py),"-m","pip","install","torch==2.9.1"]
    if platform.system() in {"Windows","Linux"} and platform.machine().lower() in {"x86_64","amd64"}:
        args+=["--index-url","https://download.pytorch.org/whl/"+("cu128" if has_nvidia() else "cpu")]
    return args
def child_env(settings):
    env=os.environ.copy()
    requested_image_provider=env.get("AETHER_IMAGE_PROVIDER",env.get("NEXORA_IMAGE_PROVIDER","")).lower()
    # Never let previously configured cloud credentials/model/service settings change portable mode.
    env.update({"AETHER_PROFILE":"local","AETHER_STORAGE_MODE":"local","AETHER_BACKGROUND_RESEARCH":"1","AETHER_PORTABLE_SESSION":"1","AETHER_DATA":str(DATA),"AETHER_PROVIDER":"native","AETHER_MODEL":settings["model"],"AETHER_NATIVE_BACKEND":settings.get("backend","transformers"),"AETHER_NATIVE_DEVICE":settings.get("device","auto"),"AETHER_IMAGES":"1" if settings["full"] else "0","AETHER_IMAGE_PROVIDER":"local","AETHER_CREATIVE_STUDIO":"0","AETHER_AUTONOMY":"1" if settings.get("allow_improvement") else "0","AETHER_LOCAL_TRAINING":"1" if settings.get("allow_training") else "0","AETHER_WEB":"0" if settings.get("offline") else "1","AETHER_IMAGE_OFFLINE":"1" if settings.get("offline") else "0","AETHER_ALLOW_CPU_IMAGES":"1" if settings.get("cpu_images") else "0","HOST":"127.0.0.1","PORT":str(settings.get("port",8000)),"HF_HOME":str(DATA/"hf_cache"),"PIP_CACHE_DIR":str(ROOT/".package-cache"),"PYTHONUTF8":"1","TOKENIZERS_PARALLELISM":"false"})
    # Explicit download/cache dir remains portable. Prevent inherited global HF offline flags blocking initial download.
    env.pop("HF_HUB_OFFLINE",None);env.pop("TRANSFORMERS_OFFLINE",None)
    if settings.get("hybrid") and not settings.get("offline"):
        # Explicit per-launch permission; secrets remain in the inherited environment.
        if requested_image_provider=="cloudflare":
            env["AETHER_IMAGE_PROVIDER"]="cloudflare"
        elif env.get("OPENROUTER_API_KEY") and (env.get("AETHER_IMAGE_MODEL") or env.get("NEXORA_IMAGE_MODEL")):env["AETHER_IMAGE_PROVIDER"]="openrouter"
    else:
        for key in ("OPENROUTER_API_KEY","CLOUDFLARE_ACCOUNT_ID","CLOUDFLARE_API_TOKEN"):env.pop(key,None)
    return env
def read_state():
    if not STATE.is_file():return None
    d=json.loads(STATE.read_text(encoding="utf-8"))
    if d.get("model") not in {"qwen-1.5b","qwen-0.5b"} or d.get("backend","transformers") not in {"transformers","gguf"} or d.get("device","auto") not in {"auto","cpu","cuda","mps"} or not isinstance(d.get("full"),bool):raise ValueError("Invalid saved installer settings. Restore or rename data/portable_settings.json.")
    return d
def save_state(s):
    DATA.mkdir(parents=True,exist_ok=True)
    tmp=STATE.with_suffix(".tmp");tmp.write_text(json.dumps(s,indent=2),encoding="utf-8");tmp.replace(STATE)
def run(cmd,**kw):
    print(">", " ".join(str(x) for x in cmd),flush=True)
    subprocess.run([str(x) for x in cmd],check=True,**kw)
def install(s,env,repair=False,offline=False):
    py=executable(env);marker=env/".installed"
    desired=json.dumps({"full":s["full"],"backend":s["backend"],"version":"4.21.2"})
    if repair or not py.is_file() or not marker.is_file() or marker.read_text()!=desired:
        if offline:raise RuntimeError("Native dependencies missing on this host. Connect to the internet and run the installer normally.")
        if shutil.disk_usage(env.parent if env.parent.exists() else ROOT).free<10*1024**3:raise RuntimeError("At least 10 GB free is required for native packages.")
        env.mkdir(parents=True,exist_ok=True)
        marker.unlink(missing_ok=True)
        # Copies, not symlinks, for removable disks. No VM; this is a dependency directory for host Python.
        venv.EnvBuilder(with_pip=True,symlinks=False).create(env)
        e=child_env(s)
        run([py,"-m","pip","install","--upgrade","pip"],env=e)
        run(torch_command(py),env=e)
        run([py,"-m","pip","install","-r",ROOT/"requirements-native.txt"],env=e)
        if s["full"]:run([py,"-m","pip","install","-r",ROOT/"requirements-images.txt"],env=e)
        if s["backend"]=="gguf":run([py,"-m","pip","install","llama-cpp-python"],env=e)
        run([py,"-c","import torch,transformers,fastapi,PIL;print('Native Python dependencies ready:', torch.__version__);print('CUDA:',torch.cuda.is_available());print('MPS:',bool(getattr(torch.backends,'mps',None) and torch.backends.mps.is_available()))"],env=e)
        marker.write_text(desired,encoding="utf-8")
    needs_chat=s["backend"]!="gguf" and not model_files(DATA/"native_models"/s["model"])[0]
    needs_full=s["full"] and (not model_files(DATA/"native_models"/"whisper-tiny")[0] or not (DATA/"image_models"/"turbo"/"model_index.json").exists())
    if needs_chat or needs_full:
        if offline:raise RuntimeError("Model weights missing. Initial model download requires internet.")
        if shutil.disk_usage(ROOT).free<(25 if s["full"] else 5)*1024**3:raise RuntimeError("Free more disk space for models (25 GB full setup, 5 GB chat only).")
        cmd=[py,ROOT/"tools/install_models.py","--model",s["model"]]
        if s["full"]:cmd+=["--full"]
        if s["backend"]=="gguf":cmd+=["--skip-chat"]
        run(cmd,env=child_env(s))
    if s["backend"]=="gguf" and not (DATA/"native_models"/"custom.gguf").is_file():raise RuntimeError("Place a trusted compatible GGUF model in data/native_models/custom.gguf, or select the standard Transformers backend.")
    return py
def doctor(s,deep=False,test=False):
    print("Host:",platform.system(),platform.machine(),"Python",platform.python_version())
    print("Drive:",ROOT,"Free GB:",round(shutil.disk_usage(ROOT).free/10**9,2))
    env=env_path(bool(s.get("host_cache")));py=executable(env)
    print("Native environment:",env,"Installed:",py.exists())
    for name in (s["model"],"whisper-tiny"):
        ok,detail=model_files(DATA/"native_models"/name,deep)
        print(name,":",detail)
    print("SDXL Turbo:", "cached (metadata present)" if (DATA/"image_models"/"turbo"/"model_index.json").is_file() else "not cached")
    print("NVIDIA driver detected:",has_nvidia())
    if py.is_file():
        run([py,ROOT/"tools/diagnostics.py"]+(["--test-model"] if test else []),env=child_env(s),cwd=ROOT)
    elif test:raise RuntimeError("Install native dependencies first.")
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--repair",action="store_true");p.add_argument("--chat-only",action="store_true");p.add_argument("--full",action="store_true");p.add_argument("--host-cache",action="store_true");p.add_argument("--offline",action="store_true");p.add_argument("--hybrid",action="store_true",help="Allow configured cloud inference keys for this launch only");p.add_argument("--model",choices=["qwen-1.5b","qwen-0.5b"]);p.add_argument("--backend",choices=["transformers","gguf"]);p.add_argument("--device",choices=["auto","cpu","cuda","mps"]);p.add_argument("--cpu-images",action="store_true");p.add_argument("--allow-improvement",action="store_true");p.add_argument("--allow-training",action="store_true",help="Opt in to scheduled local CUDA adapter training");p.add_argument("--no-run",action="store_true");p.add_argument("--yes",action="store_true");p.add_argument("--doctor",action="store_true");p.add_argument("--verify-models",action="store_true");p.add_argument("--test-model",action="store_true")
    p.add_argument("--backup",type=Path);p.add_argument("--restore",type=Path);p.add_argument("--restore-to",type=Path);p.add_argument("--include-models",action="store_true")
    p.add_argument("--engine-api",action="store_true",help="Run the independent local API instead of the web interface");p.add_argument("--port",type=int);p.add_argument("--no-browser",action="store_true");a=p.parse_args()
    if sys.version_info[:2] not in {(3,11),(3,12)}:raise RuntimeError("Use host Python 3.11 or 3.12 (64-bit). See START_HERE.md.")
    if platform.system() not in {"Windows","Darwin","Linux"}:raise RuntimeError("Unsupported operating system.")
    if sys.maxsize<2**32:raise RuntimeError("64-bit Python required.")
    if a.port is not None and not 1024<=a.port<=65535:raise ValueError("Choose port 1024–65535.")
    if sum(bool(x) for x in (a.backup,a.restore,a.doctor or a.verify_models or a.test_model))>1:raise ValueError("Choose one maintenance operation.")
    with session_lock(ROOT/".aiden-launcher.lock"):
        with session_lock(ROOT/".aiden-server.lock"):
            if a.backup:
                n=create_backup(DATA,a.backup,a.include_models);print("Backed up",n,"files to",a.backup,"(private, unencrypted)");return
            if a.restore:
                if not a.restore_to:raise ValueError("Provide --restore-to with a NEW folder.")
                n=restore_backup(a.restore,a.restore_to);print("Verified and restored",n,"files to",a.restore_to,". Existing data unchanged.");return
            if a.doctor or a.verify_models or a.test_model:
                s=read_state() or {"model":"qwen-1.5b","full":True,"backend":"transformers","device":"auto"}
                doctor(s,a.verify_models,a.test_model);return
            prepared=prepare(a)
            if prepared is None:return
        s,py=prepared
        if a.no_run:return
        e=child_env({**s,"hybrid":a.hybrid});port=e["PORT"]
        if a.engine_api:
            e["AETHER_AI_POLICY"]="independent";run([py,ROOT/"tools/aiden_engine_api.py"],env=e,cwd=ROOT);return
        run([py,"-c","from nexora.config import PASSWORD; print('Login: admin');print('Password:', PASSWORD)"],env=e,cwd=ROOT)
        print("Open http://127.0.0.1:"+port+" or http://127.0.0.1:"+port+"/gallery. To stop, press Ctrl+C.",flush=True)
        if not a.no_browser:
            timer=threading.Timer(2,lambda:webbrowser.open("http://127.0.0.1:"+port));timer.daemon=True;timer.start()
        try:run([py,ROOT/"main.py"],env=e,cwd=ROOT)
        except KeyboardInterrupt:pass
def prepare(a):
    s=read_state()
    first=s is None
    if first:
        s={"model":"qwen-1.5b","full":not a.chat_only,"backend":"transformers","device":"auto"}
        print("Aiden Aether 4.21.2 portable install — downloads native packages and model weights to your drive. Full install may use tens of GB. No paid inference required.")
        print("Model terms: https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct ; https://huggingface.co/openai/whisper-tiny ; https://huggingface.co/stabilityai/sdxl-turbo")
        if not a.yes and input("Continue with the downloads and applicable model terms? [y/N] ").strip().lower() not in {"y","yes"}:return
    if a.chat_only:s["full"]=False
    if a.full:s["full"]=True
    if a.model:s["model"]=a.model
    if a.backend:s["backend"]=a.backend
    if a.device:s["device"]=a.device
    for k in ("host_cache","offline","cpu_images","allow_improvement","allow_training"):
        if getattr(a,k):s[k]=True
    # --offline is per-launch, not a permanent setting.
    s["offline"]=a.offline
    s["port"]=a.port or (8080 if a.engine_api else 8000)
    save_state(s)
    env=env_path(s.get("host_cache",False))
    py=install(s,env,a.repair,a.offline)
    return s,py
if __name__=="__main__":
    try:main()
    except (ValueError,RuntimeError,OSError,subprocess.CalledProcessError,zipfile.BadZipFile) as e:
        print("Setup stopped:",e,file=sys.stderr);sys.exit(1)
