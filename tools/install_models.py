"""Download approved models, store a ready marker only after success."""
import argparse,os,sys,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from nexora import config,native
from portable_ops import model_files,write_model_manifest

def download(repo,path):
    from huggingface_hub import snapshot_download
    path.mkdir(parents=True,exist_ok=True)
    # Only necessary weights and data. Do not download model Python code or pickle weights.
    snapshot_download(repo_id=repo,local_dir=str(path),allow_patterns=["*.safetensors","*.json","*.txt","*.model","*.tiktoken","LICENSE*"])
    if not (path/"config.json").is_file() or not list(path.glob("*.safetensors")):raise RuntimeError("Model incomplete")
    write_model_manifest(path)
    (path/".ready").write_text(repo+"\n",encoding="utf-8")
    ok,reason=model_files(path)
    if not ok:
        (path/".ready").unlink(missing_ok=True);raise RuntimeError(reason)
def main():
    p=argparse.ArgumentParser();p.add_argument("--model",choices=list(native.MODELS),default="qwen-1.5b");p.add_argument("--full",action="store_true");p.add_argument("--skip-chat",action="store_true");a=p.parse_args()
    path=native.model_path(a.model)
    if not a.skip_chat and not model_files(path)[0]:download(native.MODELS[a.model],path)
    if a.full:
        w=native.model_root()/"whisper-tiny"
        if not model_files(w)[0]:download("openai/whisper-tiny",w)
        # Download and validate an SDXL Turbo cache in the portable data directory.
        cache=config.DATA/"image_models"/"turbo"
        if not (cache/"model_index.json").is_file():
            subprocess.run([sys.executable,str(ROOT/"tools/generate_image.py")],input=json.dumps({"action":"download","repo":"stabilityai/sdxl-turbo","cache":str(cache),"offline":False}),text=True,check=True)
if __name__=="__main__":main()
