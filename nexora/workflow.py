"""One-prompt bounded workflows. Parse explicit tasks, use existing chat, create real files."""
import re,uuid,threading
from pathlib import Path
from . import config,engine,image_intent,conversation,store
LOCK=threading.RLock()
FORMATS={"pdf":"application/pdf","docx":"application/vnd.openxmlformats-officedocument.wordprocessingml.document","md":"text/markdown","txt":"text/plain"}
FILE=re.compile(r"^[a-f0-9]{32}\.(?:pdf|docx|md|txt|html)$")
# Split only at recognizable action boundaries; do not split descriptive image phrases.
SPLIT=re.compile(r"(?:[,;]\s*(?:and\s+)?|\s+and\s+|\s+then\s+)(?=(?:please\s+)?(?:research|explain|describe|summari[sz]e|write|create|generate|make|produce|draw|paint|sketch|design|calculate|compare|save|export)\b)",re.I)
DOC=re.compile(r"^(?:please\s+)?(?:create|generate|make|write|produce|save|export)\s+(?:me\s+)?(?:an?\s+|the\s+|as\s+)?(?:(?:downloadable|a|an)\s+)?(pdf|docx|word|markdown|text|txt)\b(?:\s+(?:report|document|file))?\s*(.*)$",re.I)
IMAGE=re.compile(r"^(?:please\s+)?(?:create|generate|make|produce|draw|paint|design)\s+(?:me\s+)?(?:an?\s+|the\s+)?((?:realistic|photorealistic|cinematic|cartoon|digital|detailed|beautiful|futuristic)\s+)(?:image|picture|illustration|photo)\s+(?:of|showing|depicting)\s+(.+)$",re.I)
def plan(q):
    raw=image_intent.PREFIX.sub("",q.strip(),count=1)
    if not raw or image_intent.META.match(raw) or re.match(r"^(?:never|don't|do not)\b",raw,re.I):return None
    parts=[p.strip(" .!?") for p in SPLIT.split(raw) if p.strip(" .!?")]
    if len(parts)>8:return None
    texts=[];images=[];docs=[]
    for part in parts:
        match=DOC.match(part)
        if match and not re.match(r"^(?:generator|generation|parser|library|api|software|converter|reader|viewer)\b",match[2],re.I):
            fmt={"word":"docx","markdown":"md","text":"txt"}.get(match[1].lower(),match[1].lower())
            if fmt not in docs:docs.append(fmt)
            subject=re.sub(r"^(?:about|on|of|for)\s+","",match[2],flags=re.I).strip()
            if subject and subject.lower() not in {"it","this","that","the above","the results"}:texts.append("Write a report about "+subject)
            continue
        m=IMAGE.match(part)
        im=(m[1]+m[2]) if m else image_intent.extract(part)
        if im is not None:images.append(im);continue
        texts.append(part)
    # Preserve the exact existing single-image path; only handle mixed/explicit files.
    if not docs and not (images and texts):return None
    if len(images)>1:return {"error":"Please request one image per combined workflow."}
    if len(docs)>3:return {"error":"Choose up to three document formats per workflow."}
    if not texts:
        if images and images[0]:texts=["Describe "+images[0]]
        else:return {"error":"What subject should the document cover?"}
    subject="; ".join(texts)
    im=images[0] if images else None
    if im and re.search(r"\b(?:one|it|this|that|the subject)\b",im,re.I):
        # Only the explicitly supplied text task is used as reference, not history or files.
        im=im+" — subject context: "+texts[0]
    return {"text":subject,"image":im,"documents":docs,"online_requested":any(conversation.explicit_web(t) for t in texts) and not conversation.NO_WEB.search(q),"no_web":bool(conversation.NO_WEB.search(q))}

def folder():return config.DATA/"artifacts"
def file_path(name):
    if not FILE.fullmatch(name):raise ValueError("Invalid artifact name")
    p=folder()/name
    if not p.is_file() or p.is_symlink():raise ValueError("Artifact not found")
    return p

def create_file(fmt,title,answer,sources):
    if fmt not in FORMATS:raise ValueError("Unsupported document type")
    ident=uuid.uuid4().hex+"."+fmt
    title=title[:180];answer=answer[:30000]
    refs=[str(x.get("title","Source"))[:250]+" — "+str(x.get("url",""))[:500] for x in sources[:12]]
    text=title+"\n\n"+answer+("\n\nSources\n"+"\n".join(refs) if refs else "")
    with LOCK:
        root=folder();root.mkdir(exist_ok=True)
        if sum(1 for p in root.iterdir() if FILE.fullmatch(p.name))>=200:raise ValueError("Document storage limit reached; export and archive files first.")
        path=root/ident;tmp=root/(ident+".tmp")
        try:
            if fmt in ("txt","md"):tmp.write_text(("# " if fmt=="md" else "")+text,encoding="utf-8")
            elif fmt=="docx":
                from docx import Document
                d=Document();d.add_heading(title,0)
                for line in answer.splitlines():d.add_paragraph(line)
                if refs:
                    d.add_heading("Sources",1)
                    for ref in refs:d.add_paragraph(ref)
                d.save(tmp)
            else:
                from reportlab.lib.styles import getSampleStyleSheet
                from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
                from reportlab.lib.pagesizes import letter
                from xml.sax.saxutils import escape
                styles=getSampleStyleSheet()
                def para(x,style):return Paragraph(escape(x).replace("\n"," "),styles[style])
                story=[para(title,"Title"),Spacer(1,12)]
                for line in answer.splitlines():
                    if line.strip():story.extend([para(line,"BodyText"),Spacer(1,6)])
                if refs:
                    story.append(para("Sources","Heading2"))
                    for ref in refs:story.append(para(ref,"BodyText"))
                SimpleDocTemplate(str(tmp),pagesize=letter,title=title).build(story)
            if tmp.stat().st_size>10*1024*1024:raise ValueError("Generated document exceeds size limit")
            tmp.replace(path)
        finally:tmp.unlink(missing_ok=True)
    return {"name":"Aiden-report."+fmt,"url":"/api/artifacts/"+ident,"format":fmt,"bytes":path.stat().st_size}

def run(q):
    p=plan(q)
    if p is None:return None
    if "error" in p:return {"mode":"workflow","answer":p["error"],"artifacts":[],"sources":[]}
    # Do not pretend a failed model or unavailable current source made a report.
    r=engine.chat(p["text"],use_web=False if p["no_web"] else True if p["online_requested"] else None)
    out={**r,"mode":"workflow","artifacts":[],"workflow_errors":[]}
    if r.get("freshness")=="unavailable":
        out["workflow_errors"].append("Current evidence unavailable; no document generated from outdated information.")
    else:
        for fmt in p["documents"]:
            try:out["artifacts"].append(create_file(fmt,p["text"],r["answer"],r.get("sources",[])))
            except Exception:out["workflow_errors"].append("Could not create "+fmt.upper()+" document.")
    if p["image"] is not None:
        out["image_prompt"]=p["image"]
        out["image_backend"]=image_intent.provider_status()
    if r.get("chat_id"):
        import json
        with store.connect() as c:
            c.execute("UPDATE chat SET question=? WHERE id=?",(q,r["chat_id"]))
            c.execute("INSERT OR REPLACE INTO chat_artifacts VALUES (?,?)",(r["chat_id"],json.dumps(out["artifacts"])))
    return out
