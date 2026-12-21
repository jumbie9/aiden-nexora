"""Explicit image requests are routed without a model call or provider charge."""
import re
from . import config,cloud_image,image_studio,runtime_mode

# Only repair command vocabulary, never globally autocorrect personal names.
PREFIX=re.compile(r"^\s*(?:please\s+)?(?:(?:can|could|would|will)\s+you\s+|i(?:'d| would)\s+like\s+you\s+to\s+|i\s+want\s+you\s+to\s+)?(?:please\s+)?",re.I)
REPAIR={"genrate":"generate","generte":"generate","genarate":"generate","gernerate":"generate","creat":"create","ceate":"create","iamge":"image","imge":"image","imgae":"image","picutre":"picture","pictur":"picture","ilustration":"illustration"}
NOUN=r"(?:image|picture|illustration|photo|artwork|painting|drawing|render)"
COMMAND=re.compile(r"^(?:generate|create|make|produce|draw|design|paint|render|sketch)\s+(?:for\s+me\s+|me\s+)?(?:an?\s+|the\s+)?"+NOUN+r"(?:\s+for\s+me)?\b",re.I)
STYLED=re.compile(r"^(?:generate|create|make|produce|draw|design|paint|render|sketch)\s+(?:me\s+)?(?:an?\s+|the\s+)?((?:realistic|photorealistic|cinematic|cartoon|digital|detailed|beautiful|futuristic)\s+)"+NOUN+r"\s+(?:of|showing|depicting)\s+(.+)$",re.I)
BARE=re.compile(r"^(?:an?\s+)?"+NOUN+r"\s+(?:of|showing|depicting)\s+",re.I)
DRAW=re.compile(r"^(?:draw|paint|sketch)\s+(?:me\s+)?(?=(?:an?|the|some)\s+)(?!an?\s+(?:conclusion|comparison|analogy|distinction|inference|parallel|blank)\b)(.+)",re.I)
# A capability question is not necessarily a request for a picture.
META=re.compile(r"^(?:how\b|why\b|what\b|when\b|where\b|which\b|do not\b|don't\b|can you explain\b)",re.I)

def extract(question,force=False):
    q=question.strip()
    if not q:return "" if force else None
    core=PREFIX.sub("",q,count=1)
    # Preserve the raw subject and spelling beyond the command prefix.
    core=re.sub(r"\b[A-Za-z]+\b",lambda m:REPAIR.get(m.group().lower(),m.group()) if m.start()<25 else m.group(),core,count=5)
    if META.match(core) and not force:return None
    styled=STYLED.match(core)
    m=COMMAND.match(core)
    b=BARE.match(core)
    d=DRAW.match(core)
    if styled:subject=styled[1]+styled[2]
    elif m:
        remainder=core[m.end():].strip(" ?!.:")
        # Avoid treating technical/documentation questions as image generation.
        if re.search(r"^(?:generation|generator|processing|recognition|classification|search|api|model|file|format)\b",remainder,re.I):return q if force else None
        subject=re.sub(r"^(?:of|showing|depicting)\s+","",remainder,flags=re.I)
    elif b:subject=core[b.end():]
    elif d:subject=d.group(1)
    elif force:subject=q
    else:return None
    subject=subject.strip(" ?!.:")
    subject=re.sub(r"\b(a|the) tre\b",r"\1 tree",subject,flags=re.I)
    return subject

def provider_status():
    if runtime_mode.local_images_selected():return {"provider":"local","available":True}
    if not runtime_mode.cloud_images_allowed():return {"provider":"none","available":False,"reason":"Local mode is selected, but the local image worker is disabled. Enable it on your host; no cloud fallback was used."}
    if image_studio.offline():return {"provider":"none","available":False,"reason":"Cloud images are off in Offline image mode. Disable that mode in Image Studio if you want to use a cloud provider."}
    if cloud_image.available():return {"provider":"openrouter","available":True,"model":cloud_image.model()}
    return {"provider":"none","available":False,"reason":"Image generation is not configured. On Render set AETHER_IMAGE_PROVIDER=openrouter, AETHER_IMAGE_MODEL and OPENROUTER_API_KEY, and turn off Offline image mode. On your laptop use start_with_images.bat."}

def route(question,force=False):
    prompt=extract(question,force)
    if prompt is None:return None
    provider=provider_status()
    if not prompt:return {"mode":"image_request","answer":"What would you like the image to show? Describe the scene, and I can prepare an image request.","image_prompt":"","image_backend":provider}
    answer="Ready to generate your image." if provider["available"] else provider["reason"]
    return {"mode":"image_request","answer":answer,"image_prompt":prompt,"image_backend":provider}
