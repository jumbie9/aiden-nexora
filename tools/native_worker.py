"""Native PyTorch/optional GGUF model inference; downloaded weights only, no remote code."""
import json,sys,os
from pathlib import Path

def device_for(torch,requested):
    if requested not in {"auto","cpu","cuda","mps"}:raise ValueError("Invalid compute device")
    cuda=torch.cuda.is_available()
    mps=bool(getattr(torch.backends,"mps",None) and torch.backends.mps.is_available())
    if requested=="auto":return "cuda" if cuda else "mps" if mps else "cpu"
    if requested=="cuda" and not cuda:raise RuntimeError("CUDA unavailable")
    if requested=="mps" and not mps:raise RuntimeError("MPS unavailable")
    return requested

def chat_torch(args):
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    folder=Path(args["models"])/args["model"]
    if args["model"] not in {"qwen-1.5b","qwen-0.5b"} or not (folder/".ready").is_file():raise RuntimeError("Missing model")
    device=device_for(torch,args["device"])
    dtype=torch.float32 if device=="cpu" else torch.float16
    tokenizer=AutoTokenizer.from_pretrained(str(folder),local_files_only=True,trust_remote_code=False)
    model=AutoModelForCausalLM.from_pretrained(str(folder),local_files_only=True,trust_remote_code=False,use_safetensors=True,torch_dtype=dtype).to(device).eval()
    if args.get("adapter"):
        from peft import PeftModel
        model=PeftModel.from_pretrained(model,args["adapter"],is_trainable=False,local_files_only=True).eval()
    # Keep the current prompt and system instruction together; limit the context for small machines.
    messages=args["messages"]
    text=tokenizer.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
    tokens=tokenizer(text,return_tensors="pt",add_special_tokens=False)
    if tokens["input_ids"].shape[-1]>6144:
        # Retain beginning/system and most recent task, not arbitrary middle history.
        tokens={k:torch.cat((v[:,:768],v[:,-5376:]),dim=1) for k,v in tokens.items()}
    tokens={k:v.to(device) for k,v in tokens.items()}
    with torch.inference_mode():
        output=model.generate(**tokens,max_new_tokens=max(1,min(512,int(args.get("max_tokens",512)))),do_sample=False,pad_token_id=tokenizer.eos_token_id)
    return tokenizer.decode(output[0,tokens["input_ids"].shape[-1]:],skip_special_tokens=True)

def chat_gguf(args):
    from llama_cpp import Llama
    path=Path(args["models"])/"custom.gguf"
    if not path.is_file():raise RuntimeError("Missing GGUF model")
    # CPU default for portable wheels; native GPU builds can be selected by the owner.
    model=Llama(model_path=str(path),n_ctx=4096,n_gpu_layers=int(os.getenv("NEXORA_GGUF_GPU_LAYERS","0")),verbose=False)
    response=model.create_chat_completion(messages=args["messages"],max_tokens=max(1,min(512,int(args.get("max_tokens",512)))),temperature=.4)
    return response["choices"][0]["message"]["content"]

def transcribe(args):
    import base64,io,wave,numpy as np,torch
    from transformers import pipeline
    folder=Path(args["models"])/"whisper-tiny"
    with wave.open(io.BytesIO(base64.b64decode(args["wav"],validate=True)),"rb") as w:
        if w.getnchannels()!=1 or w.getframerate()!=16000 or w.getsampwidth()!=2 or w.getnframes()>16000*30:raise ValueError("Expected mono 16kHz PCM WAV, <=30 sec")
        audio=np.frombuffer(w.readframes(w.getnframes()),dtype="<i2").astype(np.float32)/32768
    # CPU ASR frees GPU memory for image/chat and works on hosts without CUDA.
    recognizer=pipeline("automatic-speech-recognition",model=str(folder),tokenizer=str(folder),feature_extractor=str(folder),device=-1,trust_remote_code=False,model_kwargs={"local_files_only":True,"use_safetensors":True})
    return recognizer({"raw":audio,"sampling_rate":16000})["text"]

if __name__=="__main__":
    # stdout is the JSON protocol; redirect library progress to stderr.
    from contextlib import redirect_stdout
    data=json.load(sys.stdin)
    with redirect_stdout(sys.stderr):
        result=transcribe(data) if data["action"]=="transcribe" else chat_gguf(data) if data["backend"]=="gguf" else chat_torch(data)
    print(json.dumps({"text":result},ensure_ascii=False))
