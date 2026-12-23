from contextlib import asynccontextmanager, nullcontext
from portable_ops import session_lock
import os, secrets, threading, tempfile, subprocess, sys, uuid, time, re
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse, PlainTextResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel, Field
from nexora import config, store, research, engine, evolution, scenario, image_studio, creative_studio, autonomy, crawler, lexicon, weather, discovery, cloud_image, gallery, native, assistant_tools, personal_memory, cognition, preferences, image_intent, runtime_mode, workflow, languages, proficiency, training, metacognition, web_studio, code_lab, independent_engine
# Serve only explicitly approved interface assets. Validate every referenced asset
# before startup/build so incomplete releases cannot silently disable tools.
STATIC_FILES=frozenset({"app.js","style.css","studio.js","creative_studio.js","autonomy.js","crawler_ui.js","weather_ui.js","discovery_ui.js","gallery.js","mic.js","cognition.js","settings.js","image_viewer.js","languages_ui.js","code_lab_ui.js","browser_chat.js","browser_engine_worker.js","independent_ui.js","browser_images.js","browser_workspace.js","browser_code.js","vision-mini.js","vision-mini-v1.json",*(f"vision-mini-{x}-v1.i16" for x in ("tree","forest","mountains","sunset"))})
def validate_frontend_assets():
    base=config.ROOT/"static"
    required={"vision-mini.js","vision-mini-v1.json",*(f"vision-mini-{x}-v1.i16" for x in ("tree","forest","mountains","sunset")),"browser_code.js","browser_images.js","browser_workspace.js","browser_chat.js","app.js","browser_engine_worker.js","image_viewer.js","style.css"}
    for page in ("index.html","gallery.html"):
        html=(base/page).read_text(encoding="utf-8")
        required.update(re.findall(r'(?:src|href)="/static/([A-Za-z0-9_.-]+)(?:\?[^"]*)?"',html))
    missing=sorted(name for name in required if name not in STATIC_FILES or not (base/name).is_file())
    if missing:raise RuntimeError("Frontend deployment incomplete: "+", ".join(missing))
    return True

def learning_lane(name,enabled,run,stop_event):
    """Each learning lane has its own clock; a slow model cannot block indexing."""
    while not stop_event.is_set():
        try:
            if enabled() and not stop_event.is_set():run()
        except Exception as e:store.log(name+" worker error",type(e).__name__)
        stop_event.wait(config.INTERVAL)

def start_learning_workers(stop_event):
    tasks={"language":(languages.enabled,lambda:languages.batch_cycle(stop_event)),
           "discovery":(discovery.enabled,discovery.cycle),
           "assessment":(proficiency.allowed,proficiency.cycle)}
    try:order=metacognition.worker_order()
    except Exception:order=list(tasks)
    threads=[]
    # Preserve active-goal start priority, but all eligible lanes run independently.
    for key in dict.fromkeys([*order,*tasks]):
        if key not in tasks:continue
        enabled,run=tasks[key]
        thread=threading.Thread(target=learning_lane,args=(key,enabled,run,stop_event),
                                name="learning-"+key,daemon=True)
        thread.start();threads.append(thread)
    return threads
@asynccontextmanager
async def lifespan(app):
    lock=session_lock(config.ROOT/".aiden-server.lock") if os.getenv("NEXORA_PORTABLE_SESSION")=="1" else nullcontext()
    with lock:
        validate_frontend_assets()
        store.init(); personal_memory.init(); crawler.init(); discovery.init(); cognition.recover(); creative_studio.disable()
        stop=threading.Event()
        learning_threads=start_learning_workers(stop)
        auto_thread=threading.Thread(target=autonomy.worker,args=(stop,),daemon=True); auto_thread.start()
        crawl_thread=threading.Thread(target=crawler.worker,args=(stop,),daemon=True); crawl_thread.start()
        cognitive_thread=threading.Thread(target=cognition.worker,args=(stop,),daemon=True); cognitive_thread.start()
        training_thread=threading.Thread(target=training.worker,args=(stop,),daemon=True); training_thread.start()
        try:yield
        finally:
            stop.set()
            for thread in learning_threads:thread.join(timeout=2)
            auto_thread.join(timeout=2); crawl_thread.join(timeout=2); cognitive_thread.join(timeout=2); training_thread.join(timeout=8)
app=FastAPI(title="Aiden Aether "+config.VERSION,lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
basic=HTTPBasic()
def auth(c:HTTPBasicCredentials=Depends(basic)):
    if not secrets.compare_digest(c.username.encode(),b"admin") or not secrets.compare_digest(c.password.encode(),config.PASSWORD.encode()):
        raise HTTPException(401,"Incorrect credentials",headers={"WWW-Authenticate":"Basic"})
def change(request:Request):
    if request.headers.get("x-nexora-request")!="1": raise HTTPException(403,"Missing request header")
@app.middleware("http")
async def headers(request,call_next):
    r=await call_next(request)
    r.headers["Cache-Control"]="no-store"
    r.headers["X-Content-Type-Options"]="nosniff"
    # Only the authenticated, sanitized static preview may be framed by Aiden.
    if request.url.path.startswith("/api/website-preview/") and r.status_code==200 and r.headers.get("Content-Type","").startswith("text/html"):
        r.headers["X-Frame-Options"]="SAMEORIGIN"
        r.headers["Content-Security-Policy"]=web_studio.PREVIEW_CSP
        r.headers["Referrer-Policy"]="no-referrer"
    elif request.url.path=="/static/browser_engine_worker.js" and r.status_code==200:
        r.headers["X-Frame-Options"]="DENY"
        # Unlike the main UI, this worker can fetch public model assets, not /api or credentials.
        r.headers["Content-Security-Policy"]="default-src 'none'; script-src https://esm.run https://cdn.jsdelivr.net 'wasm-unsafe-eval'; connect-src https://esm.run https://cdn.jsdelivr.net https://raw.githubusercontent.com https://huggingface.co https://*.huggingface.co https://*.hf.co; worker-src 'none'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
        r.headers["Referrer-Policy"]="no-referrer"
    else:
        r.headers["X-Frame-Options"]="DENY"
        r.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; style-src 'self' 'sha256-daeaezVoS9WIM/UcGFy9gvEyUNEAFXy3+x29P5siGVg='; img-src 'self' data: https://tile.openstreetmap.org; connect-src 'self'; worker-src 'self'; frame-src 'self'; frame-ancestors 'none'; base-uri 'none'"
    return r
@app.exception_handler(ValueError)
async def values(request,exc): return JSONResponse({"detail":str(exc)[:500]},status_code=400)
@app.get("/healthz")
def health(): return {"status":"ok","version":config.VERSION,"profile":config.PROFILE}
@app.get("/",dependencies=[Depends(auth)])
def home(): return FileResponse(config.ROOT/"static/index.html")
@app.get("/static/{name}",dependencies=[Depends(auth)])
def static(name:str):
    if name not in STATIC_FILES: raise HTTPException(404)
    return FileResponse(config.ROOT/"static"/name)
class Question(BaseModel): question:str=Field(min_length=1,max_length=2000)
class Topics(BaseModel): topics:list[str]=Field(max_length=20)
class Pause(BaseModel): paused:bool
class Candidate(BaseModel): source:str=Field(max_length=1000)
class Approval(BaseModel): sha256:str=Field(min_length=64,max_length=64)
class Option(BaseModel):
    name:str=Field(min_length=1,max_length=100)
    probability:float=Field(ge=0,le=1,allow_inf_nan=False)
    success:float=Field(ge=-1e10,le=1e10,allow_inf_nan=False)
    failure:float=Field(ge=-1e10,le=1e10,allow_inf_nan=False)
class Options(BaseModel): options:list[Option]=Field(min_length=2,max_length=10)
D=[Depends(auth),Depends(change)]
class WeatherLocation(BaseModel): location:str=Field(min_length=1,max_length=120)
@app.post("/api/weather",dependencies=D)
def weather_report(q:WeatherLocation):
    try:
        data=weather.report(q.location)
        if data.get("diagnostics"):store.log("weather fallback","; ".join(data["diagnostics"]))
        return data
    except weather.WeatherError as e:
        store.log("weather provider",str(e));raise HTTPException(503,str(e)) from None
@app.post("/api/chat",dependencies=D)
def chat(q:Question):
    try:
        combined=workflow.run(q.question)
        if combined is not None:return combined
        site=web_studio.run(q.question)
        if site is not None:return site
        program=code_lab.chat_request(q.question)
        if program is not None:return program
        route=image_intent.route(q.question)
        if route is not None:return route
        return engine.chat(q.question)
    except ValueError:
        raise
    except engine.InferenceError as e:
        store.log("inference error",str(e))
        raise HTTPException(503,str(e)) from None
    except Exception as e:
        store.log("inference error",type(e).__name__)
        raise HTTPException(503,"Model response unavailable. Check provider, model, and server settings.") from None
class BrowserChatRecord(BaseModel):
    question:str=Field(min_length=1,max_length=800)
    answer:str=Field(min_length=1,max_length=8000)
    model:str=Field(pattern=r"^Qwen2\.5-(?:0\.5|1\.5)B-Instruct-q4f(16|32)_1-MLC$")
@app.post("/api/browser-chat/record",dependencies=D)
def record_browser_chat(q:BrowserChatRecord):
    question=q.question.strip();answer=q.answer.strip()
    if not question or not answer:raise HTTPException(422,"Question and answer cannot be blank.")
    # Client-generated text is only conversation history, never evidence or training data.
    return {"chat_id":store.remember(question,answer,[],origin="browser"),"origin":"browser"}

class LabUpload(BaseModel):
    name:str=Field(min_length=1,max_length=90)
    body:str=Field(min_length=1,max_length=65536)
class LabGenerate(BaseModel):
    goal:str=Field(min_length=1,max_length=2000)
    name:str=Field(default="aiden_program.py",max_length=90)
class LabPropose(BaseModel):
    target:str=Field(min_length=1,max_length=100)
    goal:str=Field(min_length=1,max_length=2000)
    share_confirmed:bool=False
class LabID(BaseModel):
    id:str=Field(min_length=32,max_length=32)
class LabApprove(LabID):
    sha:str=Field(min_length=64,max_length=64)
class LabRun(LabID):
    confirmed:bool=False
    mode:str=Field(default="safe",pattern="^(safe|docker)$")
class LabAnalyze(LabID):
    question:str=Field(min_length=1,max_length=1000)
    share_confirmed:bool=False

@app.get("/api/code-lab",dependencies=[Depends(auth)])
def lab_status():return code_lab.status()
@app.get("/api/code-lab/file/{ident}",dependencies=[Depends(auth)])
def lab_file(ident:str):return code_lab.get(ident)
@app.get("/api/code-lab/source",dependencies=[Depends(auth)])
def lab_source(target:str):return code_lab.source_snapshot(target)
@app.get("/api/code-lab/download/{ident}",dependencies=[Depends(auth)])
def lab_download(ident:str):
    row=code_lab.downloadable(ident)
    return PlainTextResponse(row["body"],headers={"Content-Disposition":'attachment; filename="'+row["name"]+'"',"X-Content-Type-Options":"nosniff"})
@app.post("/api/code-lab/upload",dependencies=D)
def lab_upload(q:LabUpload):return code_lab.save(q.name,q.body)
@app.post("/api/code-lab/save-program",dependencies=D)
def lab_save_program(q:LabUpload):return code_lab.save(q.name,q.body,"program")
@app.post("/api/code-lab/generate",dependencies=D)
def lab_generate(q:LabGenerate):
    try:return code_lab.generate(q.goal,q.name)
    except engine.InferenceError as e:raise HTTPException(503,str(e)) from None
@app.post("/api/code-lab/propose",dependencies=D)
def lab_propose(q:LabPropose):
    try:return code_lab.propose(q.target,q.goal,q.share_confirmed)
    except engine.InferenceError as e:raise HTTPException(503,str(e)) from None
@app.post("/api/code-lab/approve",dependencies=D)
def lab_approve(q:LabApprove):return code_lab.approve(q.id,q.sha)
@app.post("/api/code-lab/run",dependencies=D)
def lab_run(q:LabRun):return code_lab.run(q.id,q.confirmed,q.mode)
@app.post("/api/code-lab/remove",dependencies=D)
def lab_remove(q:LabID):return code_lab.remove(q.id)
@app.post("/api/code-lab/analyze",dependencies=D)
def lab_analyze(q:LabAnalyze):
    try:return code_lab.analyze(q.id,q.question,q.share_confirmed)
    except engine.InferenceError as e:raise HTTPException(503,str(e)) from None

class CrawlSwitch(BaseModel): enabled:bool
class CrawlSeed(BaseModel): url:str=Field(min_length=1,max_length=1800)
@app.get("/api/crawler",dependencies=[Depends(auth)])
def crawl_status(): return crawler.status()
@app.post("/api/crawler/configure",dependencies=D)
def crawl_config(q:CrawlSwitch): return crawler.configure(q.enabled)
@app.post("/api/crawler/seed",dependencies=D)
def crawl_seed(q:CrawlSeed): return {"added":crawler.enqueue(q.url),**crawler.status()}
@app.get("/api/lexicon",dependencies=[Depends(auth)])
def lexicon_status(): return lexicon.vocabulary()
class DiscoverySwitch(BaseModel): enabled:bool
@app.get("/api/discovery",dependencies=[Depends(auth)])
def discovery_status():return discovery.status()
@app.post("/api/discovery/configure",dependencies=D)
def discovery_config(q:DiscoverySwitch):return discovery.configure(q.enabled)
@app.post("/api/discovery/run",dependencies=D)
def discovery_run():return discovery.cycle()
@app.get("/api/languages",dependencies=[Depends(auth)])
def language_status():return {**languages.status(),"assessment":proficiency.status(),"training":training.status(),"discovery_lane":{"enabled":discovery.enabled(),"running":discovery.LOCK.locked()}}
@app.post("/api/languages/configure",dependencies=D)
def language_config(q:DiscoverySwitch):return languages.configure(q.enabled)
@app.post("/api/languages/run",dependencies=D)
def language_run():return languages.batch_cycle()
@app.post("/api/languages/assessment",dependencies=D)
def assessment_config(q:DiscoverySwitch):
    store.set_setting("assessment_enabled",q.enabled)
    return proficiency.status()
@app.post("/api/languages/training/pause",dependencies=D)
def training_pause(q:DiscoverySwitch):
    if config.CLOUD:raise HTTPException(403,"Local training only")
    store.set_setting("training_paused",q.enabled)
    return training.status()
@app.post("/api/languages/training/rollback",dependencies=D)
def training_rollback():
    if config.CLOUD:raise HTTPException(403,"Local training only")
    return training.rollback()
@app.get("/api/settings",dependencies=[Depends(auth)])
def get_preferences():return {"preferences":preferences.get(),"capabilities":assistant_tools.status(),"research_paused":store.setting("paused",False),"workspace_enabled":cognition.enabled(),"discovery_enabled":discovery.enabled(),"language_learning_enabled":languages.enabled()}
@app.post("/api/settings",dependencies=D)
def save_preferences(q:preferences.Preferences):return {"preferences":preferences.save(q)}
@app.get("/api/cognition",dependencies=[Depends(auth)])
def cognitive_status(): return {**cognition.status(),"self_model":metacognition.status()}
@app.post("/api/cognition/configure",dependencies=D)
def cognitive_config(q:DiscoverySwitch):return cognition.configure(q.enabled)
@app.post("/api/cognition/refresh",dependencies=D)
def cognitive_refresh():return cognition.tick()
@app.get("/api/history",dependencies=[Depends(auth)])
def history(): return store.history()
@app.get("/api/independent/status",dependencies=[Depends(auth)])
def independent_status():
    return {"policy":config.AI_POLICY,"chat_provider":runtime_mode.status()["provider"],"image_provider":image_intent.provider_status()["provider"],"engine_configured":independent_engine.configured(),"model":independent_engine.model(),"image_model":independent_engine.image_model(),"storage":config.STORAGE_MODE,"browser_available":True,"external_ai_enabled":config.AI_POLICY!="independent","public_data":"Public research, weather and optional market feeds still need real data sources."}
@app.post("/api/independent/test",dependencies=D)
def independent_test():return independent_engine.probe()
@app.get("/api/status",dependencies=[Depends(auth)])
def status():
    return {"preferences":preferences.get(),"capabilities":assistant_tools.status(),"deployment":{"version":config.VERSION,"profile":config.PROFILE,"storage":config.STORAGE_MODE,"background_research":config.BACKGROUND_RESEARCH,"provider_configured":bool(os.getenv("OPENROUTER_API_KEY") and config.MODEL) if config.PROVIDER=="openrouter" else independent_engine.configured() if config.PROVIDER=="independent" else None,"code_changes_local_only":config.CLOUD},**store.status(),"provider":runtime_mode.status()["provider"],"model":runtime_mode.status()["model"],"web_enabled":config.ONLINE,"paused":store.setting("paused",False),"topics":store.setting("topics",[]),"images":config.IMAGE_ENABLED,"cloud_images":runtime_mode.cloud_images_allowed() and cloud_image.available() and not image_studio.offline(),"image_backend":image_intent.provider_status(),"host":gallery.host(),"native":native.status() if config.PROVIDER=="native" else None,"proposal":evolution.get(),"ranking":evolution.tuning.source()}
@app.post("/api/voice/transcribe",dependencies=D)
async def voice_transcribe(request:Request):
    if config.PROVIDER!="native":raise HTTPException(503,"Local speech recognition requires native mode.")
    import base64
    from starlette.concurrency import run_in_threadpool
    data=bytearray()
    async for chunk in request.stream():
        if len(data)+len(chunk)>1024*1024:raise HTTPException(413,"Record up to 30 seconds.")
        data.extend(chunk)
    def task():
        with engine.GPU_LOCK:return native.run("transcribe",{"wav":base64.b64encode(data).decode("ascii")})
    try:return {"text":await run_in_threadpool(task)}
    except RuntimeError as e:raise HTTPException(503,str(e)) from None

@app.post("/api/pause",dependencies=D)
def pause(p:Pause): store.set_setting("paused",p.paused); return {"paused":p.paused}
@app.post("/api/topics",dependencies=D)
def topics(t:Topics):
    clean=[x.strip()[:100] for x in t.topics if x.strip()]
    store.set_setting("topics",clean); return {"topics":clean}
@app.post("/api/research",dependencies=D)
def learn(q:Question):
    items,errors=research.research(q.question)
    return {"sources":research.evidence(items),"errors":errors}
@app.post("/api/scenario",dependencies=D)
def simulate(o:Options): return scenario.compare([x.model_dump() for x in o.options])
@app.post("/api/propose",dependencies=D)
def propose(q:Question):
    try: return evolution.propose(q.question)
    except ValueError: raise
    except Exception: raise HTTPException(503,"Model unavailable or invalid proposal")
@app.post("/api/candidate",dependencies=D)
def candidate(c:Candidate): return evolution.submit(c.source)
@app.post("/api/test",dependencies=D)
def test():
    if config.CLOUD: raise HTTPException(403,"Code testing, application and rollback are available only on the local host.")
    return evolution.test()
@app.post("/api/apply",dependencies=D)
def apply(a:Approval):
    if config.CLOUD: raise HTTPException(403,"Code testing, application and rollback are available only on the local host.")
    return evolution.apply(a.sha256)
@app.post("/api/rollback",dependencies=D)
def rollback():
    if config.CLOUD: raise HTTPException(403,"Code testing, application and rollback are available only on the local host.")
    return autonomy.manual_rollback()
@app.get("/api/backup",dependencies=[Depends(auth)])
def backup():
    from starlette.background import BackgroundTask
    fd,path=tempfile.mkstemp(suffix=".sqlite3"); os.close(fd)
    store.backup(path)
    return FileResponse(path,filename="nexora-backup.sqlite3",background=BackgroundTask(os.unlink,path))
@app.get("/api/export",dependencies=[Depends(auth)])
def portable_export():
    from nexora import deployment
    return deployment.export_response()
class ImageOffline(BaseModel): offline:bool
class ImageModel(BaseModel): model:str
def image_operation(fn):
    try: return fn()
    except RuntimeError as e: raise HTTPException(503,str(e))
@app.get("/api/studio/status",dependencies=[Depends(auth)])
def studio_status(): return image_studio.status()
@app.get("/api/studio/history",dependencies=[Depends(auth)])
def studio_history(): return image_studio.history()
@app.get("/api/studio/job/{ident}",dependencies=[Depends(auth)])
def studio_job(ident:str, request:Request):
    r=image_studio.job(ident)
    if r is None: raise HTTPException(404,"Job not found; image history survives restart")
    if r.get("private"): require_creative(request)
    return r
@app.post("/api/studio/offline",dependencies=D)
def studio_offline(q:ImageOffline):
    store.set_setting("image_offline",q.offline)
    return {"offline":image_studio.offline()}
@app.post("/api/studio/chat-model",dependencies=D)
def chat_image_model(q:ImageModel):
    if q.model not in image_studio.MODELS: raise ValueError("Unknown model")
    store.set_setting("chat_image_model",q.model)
    return {"model":q.model}
@app.post("/api/studio/download",dependencies=D)
def studio_download(q:ImageModel): return image_operation(lambda:image_studio.download(q.model))
@app.post("/api/studio/generate",dependencies=D)
def studio_generate(q:image_studio.ImageRequest): 
    return image_operation(lambda:image_studio.start("generate",image_studio.options(q)))
class CloudImageRequest(BaseModel):
    question: str = Field(min_length=1,max_length=2000)
    confirm_cloud: bool = False

def start_cloud_image(q:CloudImageRequest):
    if not runtime_mode.cloud_images_allowed():raise HTTPException(503,"Local inference mode blocks cloud image generation.")
    if image_studio.offline():
        raise HTTPException(503,"Cloud image generation is disabled in offline image mode.")
    if not cloud_image.available():
        raise HTTPException(503,"Cloud image generator is not configured. "+cloud_image.setup_message())
    if not q.confirm_cloud:
        raise HTTPException(400,"Confirm cloud image generation and possible provider charges. If no confirmation appears, update static/app.js and static/studio.js to the current version.")
    return image_operation(lambda:image_studio.start("cloud",{"prompt":q.question}))

@app.post("/api/studio/cloud",dependencies=D)
def studio_cloud(q:CloudImageRequest):
    return start_cloud_image(q)

@app.post("/api/image/prepare",dependencies=D)
def prepare_image(q:Question):return image_intent.route(q.question,force=True)

class BrowserImageRequest(BaseModel):
    question: str = Field(min_length=1,max_length=2000)
    provider: str = Field(pattern=r"^(local|independent)$")
    confirmed: bool = False

@app.post("/api/browser-image",dependencies=D)
def browser_image(q:BrowserImageRequest):
    """Browser requests only use the explicitly approved owner-operated image engine."""
    if not q.confirmed:raise HTTPException(400,"Confirm use of your own image engine.")
    backend=image_intent.provider_status()
    if not backend["available"] or backend["provider"]!=q.provider:
        raise HTTPException(409,"Your selected image engine is no longer available. Refresh settings and try again; no fallback.")
    if q.provider=="local":
        return image_operation(lambda:image_studio.start("generate",image_studio.options(image_studio.ImageRequest(prompt=q.question,model=store.setting("chat_image_model","turbo")))))
    if cloud_image.provider()!="independent":raise HTTPException(409,"Independent image engine is unavailable; no fallback.")
    return start_cloud_image(CloudImageRequest(question=q.question,confirm_cloud=True))

@app.post("/api/image",dependencies=D)
def image(q:CloudImageRequest):
    if runtime_mode.local_images_selected():
        return image_operation(lambda:image_studio.start("generate",image_studio.options(image_studio.ImageRequest(prompt=q.question,model=store.setting("chat_image_model","turbo")))))
    if runtime_mode.cloud_images_allowed() and cloud_image.configured():
        return start_cloud_image(q)
    if not runtime_mode.cloud_images_allowed():raise HTTPException(503,"Local mode selected; local image worker disabled. No cloud fallback.")
    raise HTTPException(503,"Image engine disabled. Configure a cloud image provider or run start_with_images.bat on your laptop.")
@app.get("/gallery",dependencies=[Depends(auth)])
def gallery_home():
    return FileResponse(config.ROOT/"static/gallery.html")

@app.get("/api/artifacts/{name}",dependencies=[Depends(auth)])
def artifact_file(name:str):
    try:p=workflow.file_path(name)
    except ValueError:raise HTTPException(404,"Artifact not found") from None
    fmt=p.suffix[1:]
    if fmt=="html":
        return HTMLResponse(web_studio.read_safe(p),headers={"Content-Disposition":'attachment; filename="Aiden-website.html"'})
    return FileResponse(p,media_type=workflow.FORMATS[fmt],filename="Aiden-report."+fmt)

@app.get("/api/website-preview/{name}",dependencies=[Depends(auth)])
def website_preview(name:str):
    try:
        p=workflow.file_path(name)
        if p.suffix!=".html":raise ValueError("Not an HTML artifact")
        return HTMLResponse(web_studio.read_safe(p))
    except ValueError:raise HTTPException(404,"Static preview unavailable") from None

@app.get("/api/gallery",dependencies=[Depends(auth)])
def gallery_list(offset:int=0,limit:int=24):
    if offset<0 or not 1<=limit<=100:raise HTTPException(400,"Invalid gallery page.")
    return gallery.page(offset,limit)

@app.post("/api/gallery/upload",dependencies=D)
async def gallery_upload(request:Request):
    from starlette.concurrency import run_in_threadpool
    raw=bytearray()
    async for chunk in request.stream():
        if len(raw)+len(chunk)>gallery.MAX_UPLOAD:raise HTTPException(413,"Image exceeds 20 MiB.")
        raw.extend(chunk)
    return await run_in_threadpool(gallery.save,bytes(raw),request.query_params.get("name","Uploaded image"))

@app.get("/api/images/{name}",dependencies=[Depends(auth)])
def images(name:str,download:bool=False):
    import re
    if not re.fullmatch(r"[a-f0-9]{32}\.png",name) or not (config.IMAGES/name).is_file() or (config.IMAGES/name).is_symlink(): raise HTTPException(404)
    return FileResponse(config.IMAGES/name,media_type="image/png",filename="Aiden-"+name if download else None)
class CreativeConfirmation(BaseModel): confirmed:bool
class CreativeArtRequest(BaseModel):
    preset:str=Field(max_length=40)
    model:str=Field(default="turbo",max_length=10)
    seed:int|None=Field(default=None,ge=0,le=4294967295)
def client_host(request):
    return request.client.host if request.client else ""
def require_creative(request):
    try: creative_studio.require(client_host(request))
    except PermissionError as e: raise HTTPException(403,str(e))
@app.get("/api/studio/creative/status",dependencies=[Depends(auth)])
def creative_status(request:Request): return creative_studio.status(client_host(request))
@app.post("/api/studio/creative/enable",dependencies=D)
def creative_enable(q:CreativeConfirmation,request:Request):
    try: return creative_studio.enable(client_host(request),q.confirmed)
    except PermissionError as e: raise HTTPException(403,str(e))
@app.post("/api/studio/creative/disable",dependencies=D)
def creative_disable(request:Request):
    if not creative_studio.available(client_host(request)): raise HTTPException(403,"Local launcher required")
    creative_studio.disable()
    return creative_studio.status(client_host(request))
@app.get("/api/studio/private/history",dependencies=[Depends(auth)])
def private_history(request:Request):
    require_creative(request)
    return image_studio.history(private=True)
@app.post("/api/studio/creative/generate",dependencies=D)
def creative_generate(q:CreativeArtRequest,request:Request):
    require_creative(request)
    if q.preset not in creative_studio.PRESETS: raise ValueError("Choose an approved artistic preset")
    if q.model not in image_studio.MODELS: raise ValueError("Unknown model")
    opts=image_studio.options(image_studio.ImageRequest(prompt=creative_studio.PRESETS[q.preset]["prompt"],model=q.model,seed=q.seed))
    opts["private"]=True
    return image_operation(lambda:image_studio.start("generate",opts))
@app.get("/api/studio/private/image/{name}",dependencies=[Depends(auth)])
def private_image(name:str,request:Request):
    require_creative(request)
    import re
    p=image_studio.PRIVATE/name
    if not re.fullmatch(r"[a-f0-9]{32}\.png",name) or not p.is_file() or p.is_symlink(): raise HTTPException(404)
    return FileResponse(p,media_type="image/png")
@app.post("/api/studio/private/delete/{ident}",dependencies=D)
def private_delete(ident:str,request:Request):
    require_creative(request)
    if not image_studio.ID.fullmatch(ident): raise HTTPException(404)
    p=image_studio.PRIVATE/(ident+".png")
    if not p.is_file() or p.is_symlink(): raise HTTPException(404)
    p.unlink()
    p.with_suffix(".json").unlink(missing_ok=True)
    return {"deleted":True}
class AutoSetting(BaseModel): enabled:bool
class Feedback(BaseModel):
    chat_id:int=Field(gt=0)
    source_id:int=Field(gt=0)
    useful:bool
@app.get("/api/autonomy/status",dependencies=[Depends(auth)])
def auto_status(): return autonomy.status()
@app.post("/api/autonomy/configure",dependencies=D)
def auto_configure(q:AutoSetting): return autonomy.configure(q.enabled)
@app.post("/api/autonomy/run",dependencies=D)
def auto_run():
    if not autonomy.enabled(): raise HTTPException(409,"Enable automatic improvement first")
    if autonomy.RUN_LOCK.locked(): raise HTTPException(409,"Cycle already running")
    threading.Thread(target=autonomy.cycle,daemon=True).start()
    return {"started":True}
@app.post("/api/autonomy/rollback",dependencies=D)
def automatic_rollback():
    if config.CLOUD:return autonomy.cloud_rollback()
    return autonomy.manual_rollback()
@app.post("/api/feedback",dependencies=D)
def feedback(q:Feedback):
    store.rate_source(q.chat_id,q.source_id,q.useful)
    return {"saved":True}
if __name__=="__main__":
    import uvicorn
    print("Aiden Aether • admin login. Password is in data/password.txt unless set via environment.")
    uvicorn.run(app, host=os.getenv("HOST","127.0.0.1"), port=int(os.getenv("PORT","8000")))
