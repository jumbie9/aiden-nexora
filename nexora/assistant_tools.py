"""Deterministic tool routing. Only explicit user requests trigger tools."""
import re
from datetime import datetime,timezone
from . import config,store,conversation,personal_memory,live_tools,calculator

def status():
    return {"profile":config.PROFILE,"provider":config.PROVIDER,"model":config.MODEL,"web_available":live_tools.allowed(),"storage":config.STORAGE_MODE,"memory":"SQLite explicit notes and conversation recall","memory_count":len(personal_memory.rows()),"calculator":"bounded exact arithmetic and numeric Python subset","headlines":live_tools.allowed(),"general_search_configured":live_tools.allowed() and live_tools.web_search_configured(),"stock_quotes_configured":live_tools.allowed() and live_tools.quote_configured(),"background_research_configured":config.BACKGROUND_RESEARCH,"code_testing":"local ranking sandbox only; cloud cannot run arbitrary Python","external_api":"fixed read-only adapters; no arbitrary API or account actions"}

def describe():
    s=status()
    return ("I'm Aiden Aether "+config.VERSION+", using "+s["provider"]+". "
      +("I can retrieve public web research, weather and a current headline feed when asked. " if s["web_available"] else "Public web research is currently disabled or paused. ")
      +("Optional general web search is enabled. " if s["general_search_configured"] else "Basic public research uses Wikipedia and arXiv; broad search needs optional Brave configuration. ")
      +"I retain conversation history and explicitly saved notes in my database. "
      +("Cloud storage is temporary and can be lost on restart or redeployment; export backups. " if s["storage"]=="ephemeral" else "Memory persists as long as the database is retained. ")
      +"I can calculate exact arithmetic, run a restricted numeric Python program and call configured read-only data APIs. "
      +("Stock quotes are configured but provider availability is not guaranteed; results are dated, not necessarily real-time. " if s["stock_quotes_configured"] else "Stock quotes need an optional Alpha Vantage API key and enabled web access. ")
      +("Background discovery is permitted by this configuration. " if s["background_research_configured"] else "Background discovery is disabled by this deployment profile. ")
      +"Code changes are limited to controlled local ranking tests and rollback; I cannot execute arbitrary programs or access private accounts. I can be wrong, and I simulate an empathetic conversational style rather than experience consciousness or feelings.")

def handle(q,allow_web=True):
    t=q.strip();norm=t.rstrip("?! .").lower()
    if re.fullmatch(r"(?:(?:tell me|describe|explain) (?:about )?)?(?:what (?:are|is) )?(?:your |aiden(?:'s)? )?(?:limitations|capabilities|abilities)(?: and limitations)?",norm) or norm in {"what can you do","what can't you do","what can you not do","what are your current limitations","what tools do you have","do you have live web access","can you access the internet","can you browse the web","do you have persistent memory","can you run code","can you call apis"}:
        return describe(),[], "capabilities"
    m=re.fullmatch(r"remember(?: that)? (?:my )?([^\n:=]{1,60}?)\s+(?:is|are)\s+(.{1,500})",t.rstrip(".!?"),re.I)
    if not m:m=re.fullmatch(r"remember\s+([^:=]{1,60})\s*[:=]\s*(.{1,500})",t,re.I)
    if m:
        try:key=personal_memory.save(m[1],m[2]);return "I've saved your "+key+" in my persistent notes. It will be available as long as the database is retained.",[],"memory"
        except ValueError as e:return str(e),[],"memory"
    if re.match(r"^remember(?: that)?\b",t,re.I):
        return "To save a durable note, use 'Remember my name is Rohan' or 'Remember hobby: painting'. Don't include secrets.",[],"memory"
    if norm in {"what do you remember about me","show my saved memories","list memories","show memories","what have you remembered about me"}:
        rows=personal_memory.rows()
        return ("Your explicit saved notes:\n"+"\n".join(r["key"]+": "+r["value"] for r in rows) if rows else "No explicit saved notes yet. I can still retrieve prior conversation history when available."),[],"memory"
    m=re.fullmatch(r"(?:forget|delete memory) (?:my )?(.{1,60})",t.rstrip(".!?"),re.I)
    if m:
        try:ok=personal_memory.remove(m[1]);return ("I removed the saved note. Earlier conversation transcripts may still contain it." if ok else "No explicit saved note with that name."),[],"memory"
        except ValueError as e:return str(e),[],"memory"
    m=re.fullmatch(r"(?:what (?:is|are)|what's|do you remember what (?:is|are)) my (.{1,60})",norm)
    if m:
        for r in personal_memory.rows():
            if r["key"]==m[1]:return "Your saved "+r["key"]+" is "+r["value"]+".",[],"memory"
    m=re.match(r"^(?:calculate|compute|run (?:numeric )?python(?: code)?|run calculation)\s*[: ]\s*(.+)$",t,re.I|re.S)
    if m or re.fullmatch(r"[0-9 .+*/%()\-]+[?=]?",t) and re.search(r"[+*/%\-]",t):
        code=(m[1] if m else t.rstrip("?=")).strip()
        code=re.sub(r"^\x60\x60\x60(?:python)?\s*|\s*\x60\x60\x60$","",code,flags=re.I).replace("×","*").replace("÷","/")
        pct=re.fullmatch(r"([0-9.]+)%\s+of\s+([0-9.]+)",code,re.I)
        if pct:code=f"({pct[1]}/100)*({pct[2]})"
        try:return "Calculated result:\n"+calculator.run(code),[],"calculator"
        except calculator.CalculationError as e:return str(e),[],"calculator"
    if not allow_web or conversation.NO_WEB.search(t):return None
    # Current news requests are explicit, not incidental mentions of news.
    if norm in {"news","headlines","today's headlines","todays headlines","latest headlines","latest news","current headlines","current news","what's happening today","what is happening today"} or re.fullmatch(r"(?:(?:please )?(?:show|give|tell|find|check)(?: me)? (?:the )?)(?:latest |current |today's |todays )?(?:news|headlines)(?: today)?",norm):
        try:
            items=live_tools.headlines()
            answer="Latest headlines from BBC News (publication times supplied by the feed):\n"+"\n".join(f"{i+1}. {x['title']} — {x['published']}" for i,x in enumerate(items))
            return answer,[{"id":i+1,**x} for i,x in enumerate(items)],"news"
        except live_tools.ToolError as e:return str(e),[],"news"
    m=re.fullmatch(r"(?:(?:what(?:'s| is)|show me|check|give me) (?:the )?)?(?:(?:current|latest|live) )?(?:stock price|stock quote|quote|price)(?: for| of)?\s+\$?([a-zA-Z][a-zA-Z0-9.-]{0,11})",t.rstrip("?! ."),re.I)
    if m:
        try:
            x=live_tools.quote(m[1].upper())
            return f"{x['symbol']} last available reported quote: {x['price']} as of {x['date']}. Alpha Vantage GLOBAL_QUOTE; currency depends on listing. This is not guaranteed real-time.",[{"id":1,"title":"Alpha Vantage quote documentation","url":"https://www.alphavantage.co/documentation/","publisher":"Alpha Vantage","origin":"provider reference"}],"quote"
        except live_tools.ToolError as e:return str(e),[],"quote"
    return None
