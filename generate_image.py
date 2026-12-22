"""Local image worker. Model files downloaded from fixed model repositories."""
import json, sys, tempfile, shutil, os
from pathlib import Path
def main():
    args=json.load(sys.stdin)
    from diffusers import AutoPipelineForText2Image, AutoPipelineForImage2Image
    import torch
    cache=Path(args["cache"])
    if not (cache/"model_index.json").is_file():
        if args["offline"]: raise RuntimeError("Model is not cached")
        # Load only official Diffusers-format safetensors; never enable remote code.
        pipe=AutoPipelineForText2Image.from_pretrained(args["repo"],torch_dtype=torch.float16,variant="fp16",use_safetensors=True)
        # Publish only complete model folders. Avoid presenting partial downloads as cached.
        cache.parent.mkdir(parents=True,exist_ok=True)
        stage=Path(tempfile.mkdtemp(prefix=cache.name+"-staging-",dir=cache.parent))
        try:
            pipe.save_pretrained(str(stage),safe_serialization=True,variant="fp16")
            if not (stage/"model_index.json").is_file(): raise RuntimeError("Incomplete cache")
            if cache.exists(): raise RuntimeError("Existing incomplete model folder; inspect and remove it manually")
            stage.replace(cache)
        finally:
            if stage.exists(): shutil.rmtree(stage,ignore_errors=True)
        del pipe
    if args["action"]=="download": return
    device="cuda" if torch.cuda.is_available() else "mps" if getattr(torch.backends,"mps",None) and torch.backends.mps.is_available() else "cpu"
    if device=="cpu" and os.getenv("NEXORA_ALLOW_CPU_IMAGES")!="1":raise RuntimeError("No CUDA/MPS GPU. Enable CPU image mode explicitly; it can be very slow.")
    dtype=torch.float16 if device=="cuda" else torch.float32
    editing=bool(args.get("source"))
    cls=AutoPipelineForImage2Image if editing else AutoPipelineForText2Image
    pipe=cls.from_pretrained(str(cache),torch_dtype=dtype,variant="fp16",use_safetensors=True,local_files_only=True)
    if args.get("lora_path"):
        p=Path(args["lora_path"])
        pipe.load_lora_weights(str(p.parent),weight_name=p.name,adapter_name="local",local_files_only=True,use_safetensors=True)
        pipe.set_adapters(["local"],adapter_weights=[args["lora_scale"]])
    if device=="cuda":pipe.enable_model_cpu_offload()
    else:pipe.to(device)
    kw={"prompt":args["prompt"],"width":args["width"],"height":args["height"],"num_inference_steps":args["steps"],"guidance_scale":args["guidance"],"generator":torch.Generator(device="cpu").manual_seed(args["seed"])}
    if args["negative"]: kw["negative_prompt"]=args["negative"]
    if editing:
        from PIL import Image
        with Image.open(args["source"]) as im: source=im.convert("RGB").resize((args["width"],args["height"]))
        kw.update({"image":source,"strength":args["strength"]})
        kw.pop("width"); kw.pop("height")
    image=pipe(**kw).images[0]
    image.save(args["output"],format="PNG")
if __name__=="__main__": main()
