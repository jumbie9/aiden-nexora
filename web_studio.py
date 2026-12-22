"""Explicit static webpage authoring. Never runs generated code on the server."""
import html
import json
import re
import uuid
from html.parser import HTMLParser
from . import engine, store, workflow

MAX_HTML = 96 * 1024
DOC_CSP = "default-src 'none'; script-src 'none'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'"
PREVIEW_CSP = DOC_CSP + "; frame-src 'none'; frame-ancestors 'self'; sandbox"
SAFE_TAGS = set("main section article header footer nav aside div span p h1 h2 h3 h4 h5 h6 ul ol li dl dt dd blockquote pre code strong em b i u small mark br hr table caption thead tbody tfoot tr th td figure figcaption a button details summary address time".split())
VOID = {"br", "hr"}
BLOCK = {"script", "noscript", "iframe", "frame", "frameset", "object", "embed", "svg", "math", "template", "form", "textarea", "select", "video", "audio", "canvas", "xmp", "plaintext"}
SAFE_ATTRS = {"class", "id", "style", "title", "aria-label", "role", "lang", "dir", "colspan", "rowspan", "scope"}
CSS_UNSAFE = re.compile(r"(?i)(?:url\s*\(|@import|expression\s*\(|javascript:|behavior\s*:|\\|<)")
ACTION = r"(?:write|create|generate|build|make|design|produce|code)"
# Accept ordinary conversational wording without letting arbitrary custom
# requirements fall through to the fixed Hello World template.
PREFIX = r"^(?:(?:can|could|would|will) you\s+|i (?:want|would like) you to\s+)?(?:please\s+)?"+ACTION+r"\s+(?:me\s+)?(?:an?\s+|the\s+)?"
DESCRIPTORS = r"(?:(?:simple|basic|minimal|static|responsive|modern|small|one-page|single-page|sample|demo|hello world|html/css|html)\s+){0,6}"
SITE_NOUN = r"(?:website|web\s+site|webpage|web\s+page|page|site)"
TARGET = r"(?:html(?:\s+(?:"+SITE_NOUN+r"|file|code|document))?|website|web\s+site|webpage|web\s+page|site(?!\s+(?:map|plan|survey|report)\b)|landing page|portfolio site)"
SITE_RE = re.compile(PREFIX+DESCRIPTORS+TARGET+r"\b", re.I)
HELLO_TEXT = r"""["']?hello(?:\s*,\s*|\s+)world(?:!)?["']?"""
HELLO_1 = re.compile(PREFIX+r"(?:(?:simple|basic|minimal|static|sample|demo|html(?:/css)?)\s+){0,6}"+HELLO_TEXT+r"(?:\s+(?:html\s+)?(?:"+SITE_NOUN+r"|file|example))?(?:\s+(?:in html|using html))?", re.I)
HELLO_2 = re.compile(PREFIX+DESCRIPTORS+TARGET+r"\s+(?:that (?:says|displays|shows|reads)|saying|with|displaying|showing|titled|called|and (?:display|show))\s+"+HELLO_TEXT, re.I)
DISPLAY = re.compile(r"\s*(?:(?:(?:[,;]\s*(?:(?:and|then)\s+)?)|(?:(?:and|then)\s+))(?:display|show|render|preview|open)(?:\s+it|\s+the\s+(?:page|website|web site|webpage|site))?(?:\s+(?:here|in (?:the |this )?chat|in (?:this|the) conversation))?)?(?:\s+please)?\s*[.!?]*\s*$", re.I)
HELLO_HTML = """<!doctype html>
<html lang="en">
<head><title>Hello World</title>
<style>
body { margin: 0; min-height: 100vh; display: grid; place-items: center; background: #f5f7fb; color: #17243b; font-family: system-ui, sans-serif; }
main { text-align: center; border: 1px solid #dfe6ed; background: white; padding: 3rem 2.5rem; border-radius: 1rem; box-shadow: 0 12px 45px #182c4812; max-width: 90%; }
h1 { margin: 0 0 .55rem; font-size: clamp(2rem,6vw,3rem); }
p { margin: 0; color: #52647a; }
</style></head>
<body><main><h1>Hello World!</h1><p>Welcome to my first website.</p></main></body>
</html>"""


def _normalize(q):
    return " ".join(q.strip().translate(str.maketrans({"“":'"',"”":'"',"‘":"'","’":"'"})).split())


def hello_request(q):
    t = _normalize(q)
    if not re.search(r"\b(?:html|website|web site|webpage|web page|page|site)\b",t,re.I):return False
    for pattern in (HELLO_1, HELLO_2):
        match = pattern.match(t)
        if match and DISPLAY.fullmatch(t[match.end():]):return True
    return False


def site_request(q):
    t = _normalize(q)
    return hello_request(t) or bool(SITE_RE.match(t))


def _css_safe(value):
    return len(value) <= MAX_HTML and not CSS_UNSAFE.search(value)


class StaticPage(HTMLParser):
    """Rebuild a small allowlisted subset; do not serialize arbitrary input markup."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts=[]
        self.styles=[]
        self.title=[]
        self.stack=[]
        self.suppressed=[]
        self.in_style=False
        self.in_title=False
        self.visible=False

    def handle_starttag(self,tag,attrs):
        if self.suppressed:
            if tag in BLOCK and tag not in {"embed","frame"}:self.suppressed.append(tag)
            return
        if tag in BLOCK:
            if tag not in {"embed","frame"}:self.suppressed.append(tag)
            return
        if self.in_style or self.in_title:return
        if tag=="style":self.in_style=True;return
        if tag=="title":self.in_title=True;return
        if tag not in SAFE_TAGS:return
        pairs=[]
        for k,v in attrs:
            if k not in SAFE_ATTRS or not isinstance(v,str) or len(v)>2000:continue
            if k=="style" and not _css_safe(v):continue
            if k in ("colspan","rowspan") and not re.fullmatch(r"[1-9][0-9]?",v):continue
            pairs.append(f' {k}="{html.escape(v,quote=True)}"')
        if tag=="button":pairs.append(' type="button" disabled')
        self.parts.append("<"+tag+"".join(pairs)+">")
        if tag not in VOID:self.stack.append(tag)

    def handle_startendtag(self,tag,attrs):
        # HTML treats non-void self-closing markup as a start tag; rebuild a
        # balanced closed element, or ignore a disallowed self-closing element.
        if tag in BLOCK:return
        self.handle_starttag(tag,attrs)
        if tag not in VOID:self.handle_endtag(tag)

    def handle_endtag(self,tag):
        if self.suppressed:
            if tag==self.suppressed[-1]:self.suppressed.pop()
            return
        if self.in_style:
            if tag=="style":self.in_style=False
            return
        if self.in_title:
            if tag=="title":self.in_title=False
            return
        if tag in self.stack:
            while self.stack:
                top=self.stack.pop()
                self.parts.append("</"+top+">")
                if top==tag:break

    def handle_data(self,data):
        if self.suppressed:return
        if self.in_style:
            if _css_safe(data):self.styles.append(data)
            return
        if self.in_title:
            self.title.append(data);return
        if data.strip():self.visible=True
        self.parts.append(html.escape(data,quote=False))

    def document(self):
        if not self.visible:raise ValueError("No displayable static webpage content was produced.")
        title=" ".join("".join(self.title).split())[:120] or "Aiden website"
        body=("".join(self.parts)+"".join("</"+tag+">" for tag in reversed(self.stack))).strip()
        css="\n".join(self.styles).strip()
        style="<style>\n"+css+"\n</style>" if css else ""
        # This meta policy also applies when a downloaded copy is opened locally.
        return ('<!doctype html>\n<html lang="en"><head>\n<meta charset="utf-8">\n'
                '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                '<meta http-equiv="Content-Security-Policy" content="'+html.escape(DOC_CSP,quote=True)+'">\n'
                '<title>'+html.escape(title)+'</title>\n'+style+'\n</head><body>\n'+body+'\n</body></html>\n')


def safe_html(raw):
    if not isinstance(raw,str) or len(raw.encode("utf-8"))>MAX_HTML:
        raise ValueError("Webpage output exceeds the static HTML size limit.")
    # Model output may be in a single fenced block. Do not display surrounding prose as website content.
    match=re.fullmatch(r"\s*```(?:html)?\s*\n(.*?)\n?\s*```\s*",raw,re.I|re.S)
    if match:raw=match.group(1)
    if not re.search(r"<\s*(?:html|body|main|div|section|article|h[1-6]|p|header|ul|table)\b",raw,re.I):
        raise ValueError("The selected model did not return a displayable HTML page. Try a simpler static page.")
    parser=StaticPage()
    parser.feed(raw)
    parser.close()
    result=parser.document()
    if len(result.encode("utf-8"))>MAX_HTML:raise ValueError("Webpage output exceeds the static HTML size limit.")
    return result


def read_safe(path):
    # Backups may contain externally supplied files, so never serve stored
    # markup directly even when its filename looks like a generated artifact.
    if path.stat().st_size>MAX_HTML:raise ValueError("Webpage exceeds the preview size limit.")
    with path.open("rb") as stream:
        data=stream.read(MAX_HTML+1)
    if len(data)>MAX_HTML:raise ValueError("Webpage exceeds the preview size limit.")
    return safe_html(data.decode("utf-8"))


def create_page(source,q,local=False):
    document=safe_html(source)
    ident=uuid.uuid4().hex+".html"
    answer=("I created a static Hello World webpage locally, without contacting the AI provider. "
            if local else "I created a static webpage using the selected AI model. ")
    answer+="You can preview it below, view the HTML source, or download the file."
    artifact={"name":"Aiden-website.html","url":"/api/artifacts/"+ident,"format":"html",
              "bytes":len(document.encode("utf-8"))}
    with workflow.LOCK:
        root=workflow.folder();root.mkdir(exist_ok=True)
        if sum(1 for p in root.iterdir() if workflow.FILE.fullmatch(p.name))>=200:
            raise ValueError("Artifact storage limit reached; export and archive files first.")
        path=root/ident;tmp=root/(ident+".tmp")
        try:
            tmp.write_text(document,encoding="utf-8")
            tmp.replace(path)
            chat_id=store.remember(q,answer,[])
            with store.connect() as db:
                db.execute("INSERT OR REPLACE INTO chat_artifacts VALUES (?,?)",(chat_id,json.dumps([artifact])))
        except BaseException:
            path.unlink(missing_ok=True)
            raise
        finally:
            tmp.unlink(missing_ok=True)
    return {"mode":"workflow","answer":answer,"chat_id":chat_id,"sources":[],"research_errors":[],
            "workflow_errors":[],"artifacts":[artifact],"freshness":"local" if local else "unverified_or_offline",
            "tone":"neutral","evidence_status":"Static HTML artifact; no live public web lookup or code execution."}


def run(q):
    if not site_request(q):return None
    if hello_request(q):return create_page(HELLO_HTML,q,local=True)
    # The only information sent to the selected inference backend is the explicit
    # website request and fixed task instructions. No research, saved notes or secrets.
    messages=[{"role":"system","content":"Create a small standalone static HTML webpage for the user's request. "
               "Return only HTML, with inline CSS in a style element. No JavaScript, forms, remote links, "
               "images, network calls, iframes or external dependencies. Make the design responsive. "
               "Do not claim anything has been deployed or executed."},
              {"role":"user","content":q}]
    try:source=engine.infer(messages)
    except engine.InferenceError as e:
        raise engine.InferenceError(str(e)+" A basic Hello World webpage can be generated locally; custom designs need the selected model.") from None
    return create_page(source,q)
