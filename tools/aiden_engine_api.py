"""Owner-operated inference API: local native text and cached SDXL images.
Run via the prepared portable runtime, not on Render's free web instance.
The server listens only on loopback; private HTTPS ingress is a separate owner decision.
"""
import base64,hmac,os,secrets,sys,time,uuid,threading
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi import FastAPI,Depends,HTTPException,Header
from pydantic import BaseModel,Field,ConfigDict,model_validator
from nexora import config,store,native,image_studio,engine,vision_mini
from portable_ops import session_lock

VISION_LOCK=threading.Lock()

class Message(BaseModel):
    model_config=ConfigDict(extra="forbid")
    role:Literal["system","user","assistant"]
    content:str=Field(min_length=1,max_length=12000)
class Chat(BaseModel):
    model_config=ConfigDict(extra="forbid")
    model:str=Field(min_length=1,max_length=200)
    messages:list[Message]=Field(min_length=1,max_length=32)
    stream:Literal[False]=False
    max_tokens:int=Field(default=512,ge=1,le=512)
class Image(BaseModel):
    model_config=ConfigDict(extra="forbid")
    model:Literal["turbo","sdxl","vision-mini"]="turbo"
    prompt:str=Field(min_length=1,max_length=2000)
    n:Literal[1]=1
    size:str=Field(default="512x512",pattern=r"^\d{3,4}x\d{3,4}$")
    steps:int|None=Field(default=None,ge=1,le=40)
    guidance:float|None=Field(default=None,ge=0,le=12,allow_inf_nan=False)
    seed:int|None=Field(default=None,ge=0,le=4294967295)
    negative:str=Field(default="",max_length=1000)
    response_format:Literal["b64_json"]="b64_json"
    def studio_request(self):
        width,height=map(int,self.size.split("x"))
        return image_studio.ImageRequest(prompt=self.prompt,model=self.model,width=width,height=height,steps=self.steps,guidance=self.guidance,seed=self.seed,negative=self.negative)
    @model_validator(mode="after")
    def check_options(self):
        if self.model=="vision-mini":
            if self.size!="768x512" or self.steps is not None or self.guidance is not None or self.negative.strip():
                raise ValueError("Vision Mini requires 768x512, optional seed and no diffusion controls.")
            if not vision_mini.parse(self.prompt):raise ValueError("Vision Mini supports tree, forest, mountains or sunset; day, dusk or night.")
        else:self.studio_request()
        return self

def create_app(key):
    if not isinstance(key,str) or len(key)<24:raise ValueError("Set a private engine key of at least 24 characters.")
    @asynccontextmanager
    async def lifespan(app):
        store.init()
        yield
    api=FastAPI(title="Aiden Independent Engine",docs_url=None,redoc_url=None,openapi_url=None,lifespan=lifespan)
    def authorized(authorization:str|None=Header(default=None)):
        value=authorization or ""
        if not value.startswith("Bearer ") or not hmac.compare_digest(value[7:].encode(),key.encode()):
            raise HTTPException(401,"Aiden engine authentication required",headers={"WWW-Authenticate":"Bearer"})
    auth=[Depends(authorized)]
    @api.get("/health")
    def health():return {"status":"ok","service":"aiden-engine","version":config.VERSION}
    @api.get("/v1/models",dependencies=auth)
    def models():
        ids=[]
        if native.status()["ready"]:ids=list(dict.fromkeys(["aiden-local",config.MODEL]))
        if vision_mini.available():ids.append("vision-mini")
        if config.IMAGE_ENABLED:ids += [m for m in image_studio.MODELS if image_studio.cached(m)]
        return {"object":"list","data":[{"id":m,"object":"model","owned_by":"aiden-local"} for m in ids]}
    @api.post("/v1/chat/completions",dependencies=auth)
    def chat(req:Chat):
        if req.model not in {"aiden-local",config.MODEL}:raise HTTPException(404,"Model not served by this engine.")
        if sum(len(m.content) for m in req.messages)>30000:raise HTTPException(422,"Input too large.")
        if not native.status()["ready"]:raise HTTPException(503,"Native model is not installed. Prepare the full or chat-only installer.")
        if not engine.GPU_LOCK.acquire(blocking=False):raise HTTPException(409,"Local engine busy.")
        try:answer=native.run("chat",{"messages":[m.model_dump() for m in req.messages],"max_tokens":req.max_tokens})
        except RuntimeError:raise HTTPException(503,"Local model failed; see host diagnostics.") from None
        finally:engine.GPU_LOCK.release()
        return {"id":"chatcmpl-"+uuid.uuid4().hex,"object":"chat.completion","created":int(time.time()),"model":req.model,"choices":[{"index":0,"message":{"role":"assistant","content":answer},"finish_reason":"stop"}]}
    @api.post("/v1/images/generations",dependencies=auth)
    def image(req:Image):
        if req.model=="vision-mini":
            if not vision_mini.available():raise HTTPException(503,"Vision Mini files are not installed.")
            if not VISION_LOCK.acquire(blocking=False):raise HTTPException(409,"Vision Mini engine busy.")
            try:
                out=vision_mini.generate(req.prompt,req.seed)
                return {"created":int(time.time()),"data":[{"b64_json":base64.b64encode(out["png"]).decode(),"seed":out["seed"],"width":out["width"],"height":out["height"],"model":out["model"]}]}
            except (OSError,ValueError,RuntimeError):raise HTTPException(503,"Vision Mini generation failed; verify the model files.") from None
            finally:VISION_LOCK.release()
        if not config.IMAGE_ENABLED or not image_studio.cached(req.model):raise HTTPException(503,"Install and cache the selected local image model first; no automatic model download.")
        if engine.GPU_LOCK.locked():raise HTTPException(409,"Local engine busy.")
        try:
            args=image_studio.options(req.studio_request())
            args["offline"]=True
            meta=image_studio.generate(args)
            path=config.IMAGES/(meta["id"]+".png")
            if path.is_symlink() or not path.is_file() or path.stat().st_size>16*1024*1024:raise RuntimeError()
            raw=path.read_bytes()
            return {"created":int(time.time()),"data":[{"b64_json":base64.b64encode(raw).decode(),"seed":args["seed"],"width":args["width"],"height":args["height"],"steps":args["steps"]}]}
        except (RuntimeError,ValueError,OSError):raise HTTPException(503,"Local image generation failed; check GPU and cached model.") from None
    return api

def main():
    if config.CLOUD or config.PROVIDER!="native":raise SystemExit("Engine API requires local profile and native model. Use bootstrap.py --engine-api.")
    key=os.getenv("NEXORA_ENGINE_API_KEY","").strip()
    if not key:
        path=config.DATA/"engine_api_key.txt"
        if not path.exists():
            fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
            with os.fdopen(fd,"w",encoding="utf8") as f:f.write(secrets.token_urlsafe(40))
        key=path.read_text(encoding="utf8").strip()
        print("Private engine key stored in",path," — do not upload this file.",flush=True)
    port=int(os.getenv("PORT","8080"))
    if not 1024<=port<=65535:raise SystemExit("Invalid engine port.")
    import uvicorn
    with session_lock(config.ROOT/".aiden-server.lock"):
        print(f"Aiden Engine: http://127.0.0.1:{port}/v1 (loopback only).",flush=True)
        uvicorn.run(create_app(key),host="127.0.0.1",port=port)
if __name__=="__main__":main()
