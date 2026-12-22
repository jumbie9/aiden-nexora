"""Local native worker. No Ollama or external inference service."""
import json,os,subprocess,sys
from . import config
from portable_ops import model_files

MODELS={"qwen-1.5b":"Qwen/Qwen2.5-1.5B-Instruct","qwen-0.5b":"Qwen/Qwen2.5-0.5B-Instruct"}
def model_root():return config.DATA/"native_models"
def model_path(name=None):
    name=name or config.MODEL
    if name not in MODELS:raise RuntimeError("Unknown native model. Use the portable installer.")
    return model_root()/name
def status():
    name=config.MODEL
    ready=name in MODELS and model_files(model_path(name))[0]
    backend=os.getenv("NEXORA_NATIVE_BACKEND","transformers")
    if backend=="gguf":
        ready=(model_root()/"custom.gguf").is_file()
    return {"backend":backend,"model":name,"ready":ready,"models":[{"id":k,"repo":v,"installed":model_files(model_path(k))[0]} for k,v in MODELS.items()],"whisper_ready":model_files(model_root()/"whisper-tiny")[0]}
def run(action,payload):
    if action=="chat" and not status()["ready"]:raise RuntimeError("Native model not installed. Run the portable installer with --repair.")
    if action=="transcribe" and not status()["whisper_ready"]:raise RuntimeError("Local speech model not installed. Run the portable installer with --repair.")
    if action=="chat":
        from . import training
        payload={**payload,"adapter":training.active_adapter()}
    env=os.environ.copy()
    env.update({"HF_HUB_OFFLINE":"1","TRANSFORMERS_OFFLINE":"1","TOKENIZERS_PARALLELISM":"false"})
    try:
        result=subprocess.run([sys.executable,str(config.ROOT/"tools/native_worker.py")],input=json.dumps({"action":action,"model":config.MODEL,"models":str(model_root()),"backend":os.getenv("NEXORA_NATIVE_BACKEND","transformers"),"device":os.getenv("NEXORA_NATIVE_DEVICE","auto"),**payload}),encoding="utf-8",capture_output=True,timeout=300,env=env)
    except subprocess.TimeoutExpired:raise RuntimeError("Local inference timed out. Try the smaller model or use a faster host.") from None
    except OSError:raise RuntimeError("Could not launch the native inference worker.") from None
    if result.returncode:
        raise RuntimeError("Local model failed. Run the installer diagnostics; check RAM, native dependencies and model files.")
    try:
        data=json.loads(result.stdout)
        answer=data["text"]
        if not isinstance(answer,str) or not answer.strip():raise ValueError()
        return answer.strip()
    except (TypeError,KeyError,ValueError):raise RuntimeError("Native model returned no usable text.") from None
