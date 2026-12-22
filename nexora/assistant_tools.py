"""Deterministic tool routing. Only explicit user requests trigger tools."""
import re
from datetime import datetime,timezone
from . import config,store,conversation,personal_memory,live_tools,calculator,cognition,preferences

def status():
    from . import autonomy,discovery,image_intent,runtime_mode,languages,code_lab
    return {"image_generation":image_intent.provider_status()["provider"],"profile":config.PROFILE,"runtime":runtime_mode.status(),"provider":runtime_mode.status()["provider"],"model":runtime_mode.status()["model"],"web_available":live_tools.allowed(),"storage":config.STORAGE_MODE,"memory":"SQLite explicit notes and conversation recall","memory_count":len(personal_memory.rows()),"calculator":"bounded exact arithmetic and numeric Python subset","headlines":live_tools.allowed(),"general_search_configured":live_tools.allowed() and live_tools.web_search_configured(),"stock_quotes_configured":live_tools.allowed() and live_tools.quote_configured(),"background_research_configured":config.BACKGROUND_RESEARCH,"code_testing":"Python syntax validation, bounded Safe Python and "+("isolated local Docker execution" if code_lab.docker_enabled() else "optional local Docker execution"),"programming_lab":True,"workspace_files":"explicitly uploaded text files; selected-file analysis with consent","application_code_proposals":"selected Python modules; review, approve and export","self_improvement_enabled":autonomy.enabled(),"self_improvement_available":autonomy.available(),"independent_learning_active":discovery.enabled(),"language_learning_active":languages.enabled(),"external_api":"fixed read-only adapters; no arbitrary API or account actions"}

def describe():
    s=status()
    return ("I'm Aiden Aether "+config.VERSION+", using "+s["provider"]+". "
      +("I can retrieve public web research, weather and a current headline feed when asked. " if s["web_available"] else "Public web research is currently disabled or paused. ")
      +("Optional general web search is enabled. " if s["general_search_configured"] else "Basic public research uses Wikipedia and arXiv; broad search needs optional Brave configuration. ")
      +"I retain conversation history and explicitly saved notes in my database. "
      +("Cloud storage is temporary and can be lost on restart or redeployment; export backups. " if s["storage"]=="ephemeral" else "Memory persists as long as the database is retained. ")
      +("I can generate images using the configured "+s["image_generation"]+" image engine; request a picture directly in chat. " if s["image_generation"]!="none" else "Image generation needs a configured image engine; I can detect image requests and report setup requirements. ")
      +"I can calculate exact arithmetic, create downloadable Python source and static HTML webpages with an isolated preview, and call configured read-only data APIs. My Programming Lab accepts explicitly uploaded text files, validates Python syntax, and drafts changes to selected parts of my own source for review, approval and export. "
      +("Isolated local Docker execution is configured; run a selected program only after confirmation. " if s["code_testing"].endswith("isolated local Docker execution") else "This deployment can check Python syntax and execute a bounded Safe Python subset; full Python execution requires local Docker and explicit enablement. ")
      +("Stock quotes are configured but provider availability is not guaranteed; results are dated, not necessarily real-time. " if s["stock_quotes_configured"] else "Stock quotes need an optional Alpha Vantage API key and enabled web access. ")
      +("Background discovery is permitted by this configuration. " if s["background_research_configured"] else "Background discovery is disabled by this deployment profile. ")
      +("I monitor my operational state and maintain evidence-retrieval forecasts in an experimental shared workspace. " if cognition.enabled() else "The experimental operational workspace is paused. ")
      +("Dedicated language study is active. " if s["language_learning_active"] else "Dedicated language study is paused or disabled. ")
      +("I independently choose public subjects and index evidence when discovery is active. " if s["independent_learning_active"] else "Independent learning is currently inactive. ")
      +("My automatic ranking-code improvement is enabled: I can generate, test, deploy and roll back a restricted arithmetic function. " if s["self_improvement_enabled"] else "Automatic ranking-code improvement is currently off; enable it in Admin Lab if available. ")
      +"Explicitly requested public subjects have a persistent study notebook with dated sources and scheduled reviews. Ask me to learn about a public topic or show my study topics. I learn by retaining public evidence and using weak retrieval-training signals and feedback; background indexing does not retrain model weights. A separately enabled local adapter trainer can update small additional neural-network weights only after fixed regression tests; it cannot train hosted OpenRouter model weights. I can propose changes to my application and export the approved replacement; deployment remains an administrator action. I can work with explicitly supplied workspace files, not unrestricted private accounts or the host filesystem. I can be wrong; I use natural empathy without claiming genuine subjective experience.")

def handle(q,allow_web=True):
    t=q.strip();norm=t.rstrip("?! .").lower()
    from . import languages,metacognition,study
    norm=norm.replace("’","'")
    if re.fullmatch(r"(?:please (?:tell me )?|tell me )?(?:what (?:are (?:all of )?the (?:things |limits )?(?:that )?you (?:cannot|can't|can not) do|(?:can you not|can't you|cannot you) do|do you (?:lack|have trouble with))|(?:what|which) (?:things|tasks) (?:can you not|can't you|cannot you) do|(?:what (?:are|is) )?(?:your|the) (?:current )?(?:restrictions|limitations|limits|capabilities|abilities)|(?:can|could|are) you (?:write(?: and run)? (?:your own )?code|rewrite yourself|modify your own code|access my (?:files|private files|accounts)|remember (?:things|information) (?:long.term|between sessions)|able to write your own code))",norm) or norm in {"what are your restrictions","what can't you do","what cant you do","what are the things you can't do","what are the limits of what you can't do","what can't you do right now","do you have long-term memory","can you run arbitrary programs","can you write your own code","can you access private files","can you rewrite your own code"}:
        return describe(),[],"capabilities"
    if norm in {"write your own code","i want you to write your own code","show programming lab","open programming lab","improve your own code","rewrite your own code"}:
        return ("I can write Python programs and draft changes to selected parts of my application. Open Admin Lab → Programming Lab, choose an application module, describe the improvement, and confirm the model request. I'll save a proposed replacement and diff for your review. Once approved, download it for testing and deployment. For standalone programs, ask me to write a Python script; Safe Python is available in Admin Lab, and local Docker execution is available when configured. I won't claim a proposal has been installed until your deployment actually changes.",[],"capabilities")
    requested=languages.learning_request(t)
    if requested is not None:return requested,[],"language_learning"
    language_report=languages.study_report(t)
    if language_report is not None:return language_report
    directed=study.handle(t,allow_web=allow_web)
    if directed is not None:return directed
    section=metacognition.question_section(t)
    if section in {"learning_method","learning_now","learning_memory"}:
        return metacognition.learning_process(section),[],"learning"
    if section=="learning":
        answer,sources=metacognition.learning_report()
        return answer,sources,"learning"
    if section is not None:
        return metacognition.describe(section),[],"workspace"
    if languages.skill_question(t):return languages.describe(),[],"language_learning"
    if norm in {"show your improvement progress","show self improvement","show self-improvement"}:
        from . import autonomy,discovery
        d=discovery.status();a=autonomy.status();last=d["last"];cycle=a["last"]
        return ("Independent learning: "+("active" if d["enabled"] else "paused or disabled")+". Indexed "+str(d["counts"].get("learned",0))+" researched subjects. Last topic: "+str(last.get("topic","none"))+". Automatic ranking improvement: "+("active" if a["enabled"] else "off")+". Last update: "+str(cycle.get("status","none"))+". "+str(cycle.get("detail",""))+" Active revision "+a["active_hash"][:12]+". Library training/validation pairs: "+str(a["library_training_pairs"])+"/"+str(a["library_validation_pairs"])+". These are retrieval signals, not language-model retraining."),[],"learning"
    if norm in {"show your workspace","what are you working on","what are you thinking","what is your current focus","show your research goals","show cognitive status"}:return cognition.describe(),[],"workspace"
    if re.fullmatch(r"(?:(?:tell me|describe|explain) (?:about )?)?(?:what (?:are|is) )?(?:your |aiden(?:'s)? )?(?:limitations|capabilities|abilities)(?: and limitations)?",norm) or norm in {"what can you do","what can't you do","what can you not do","what are your current limitations","what tools do you have","do you have live web access","can you access the internet","can you browse the web","do you have persistent memory","can you run code","can you call apis","can you rewrite yourself","can you rewrite your own code","can you learn on your own","can you train yourself","can you train on your own","can you improve yourself"}:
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
        raw_code=re.sub(r"^\x60\x60\x60(?:python)?\s*|\s*\x60\x60\x60$","",code,flags=re.I)
        code=raw_code.replace("×","*").replace("÷","/")
        pct=re.fullmatch(r"([0-9.]+)%\s+of\s+([0-9.]+)",code,re.I)
        if pct:code=f"({pct[1]}/100)*({pct[2]})"
        try:return "Calculated result:\n"+calculator.run(code),[],"calculator"
        except calculator.CalculationError as e:
            if re.match(r"^run python(?: code)?\b",t,re.I):
                from . import safe_script
                try:
                    result=safe_script.run(raw_code)
                    return "Safe Python output:\n"+(result or "(No printed output.)"),[],"calculator"
                except safe_script.ScriptError as error:return str(error),[],"calculator"
            return str(e),[],"calculator"
    if not allow_web or conversation.NO_WEB.search(t):return None
    # Current news requests are explicit, not incidental mentions of news.
    if norm in {"news","headlines","today's headlines","todays headlines","latest headlines","latest news","current headlines","current news","what's happening today","what is happening today"} or re.fullmatch(r"(?:(?:please )?(?:show|give|tell|find|check)(?: me)? (?:the )?)(?:latest |current |today's |todays )?(?:news|headlines)(?: today)?",norm):
        try:
            items=live_tools.headlines()
            answer="Latest headlines from BBC News (publication times supplied by the feed):\n"+"\n".join(f"{i+1}. {x['title']} — {x['published']}" for i,x in enumerate(items))
            return answer,[{"id":i+1,**x} for i,x in enumerate(items)],"news"
        except live_tools.ToolError as e:return str(e),[],"news"
    m=re.fullmatch(r"(?:(?:what(?:'s| is)|show me|check|give me) (?:the )?)?(?:(?:current|latest|live|real[- ]time) )?(?:stock price|stock quote|quote|price)(?: for| of)?\s+\$?([a-zA-Z][a-zA-Z0-9.-]{0,11})",t.rstrip("?! ."),re.I)
    if not m:
        m=re.fullmatch(r"(?:(?:what(?:'s| is)|show me|check|give me) (?:the )?)?(?:(?:current|latest|live|real[- ]time) )?(?:stock price|stock quote|quote|price)(?: for| of)?\s+\$?([a-zA-Z][a-zA-Z0-9.-]{0,11}) (?:right now|today)",norm,re.I)
    if not m:
        m=re.fullmatch(r"\$?([a-zA-Z][a-zA-Z0-9.-]{0,11}) (?:stock price|stock quote|share price)(?: (?:right now|today|live|real[- ]time))?",norm,re.I)
    if m:
        if re.search(r"\b(?:live|real[- ]time|right now)\b",norm) and preferences.get()["quote_feed"]!="realtime":
            return "You requested a real-time quote. Select Real-time US feed in Settings → Live information and confirm your Alpha Vantage entitlement. No daily or delayed price was substituted.",[],"quote"
        try:
            x=live_tools.quote(m[1].upper())
            feed=x.get("requested_feed","latest")
            label={"latest":"Last available daily quote","delayed":"15-minute delayed feed requested","realtime":"Real-time US feed requested"}[feed]
            return f"{x['symbol']} — {label}: {x['price']} as of trading date {x['date']}. Retrieved {x.get('retrieved_at','time unavailable')}. Alpha Vantage GLOBAL_QUOTE; currency depends on listing. Provider supplies the trading date, not an exact trade timestamp. This is not guaranteed real-time.",[{"id":1,"title":"Alpha Vantage quote documentation","url":"https://www.alphavantage.co/documentation/","publisher":"Alpha Vantage","origin":"provider reference"}],"quote"
        except live_tools.ToolError as e:return str(e),[],"quote"
    return None
