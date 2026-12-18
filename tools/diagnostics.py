"""Local diagnostics, optional real inference smoke test; no downloading."""
import sys,os,time,json,importlib.util
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ.update({"HF_HUB_OFFLINE":"1","TRANSFORMERS_OFFLINE":"1"})
def main():
    import torch,transformers
    print("PyTorch:",torch.__version__,"Transformers:",transformers.__version__)
    print("CUDA:",torch.cuda.is_available(),"MPS:",bool(getattr(torch.backends,"mps",None) and torch.backends.mps.is_available()))
    if torch.cuda.is_available():print("GPU:",torch.cuda.get_device_name(0),"VRAM GiB:",round(torch.cuda.get_device_properties(0).total_memory/1024**3,2))
    print("Diffusers:",bool(importlib.util.find_spec("diffusers")),"GGUF backend:",bool(importlib.util.find_spec("llama_cpp")))
    if "--test-model" in sys.argv:
        from nexora import native
        start=time.monotonic()
        result=native.run("chat",{"messages":[{"role":"user","content":"Reply with a short sentence explaining gravity."}]})
        print("Native inference completed in",round(time.monotonic()-start,2),"seconds:",result)
if __name__=="__main__":main()
