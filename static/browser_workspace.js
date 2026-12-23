/* Independent browser workspace. Explicit opt-in device notes and controlled,
   script-free HTML composition. Never contacts an inference or storage API. */
(function(){
 const KEY="aiden.device-memory.v1",LIMIT=48,NOTE_LIMIT=300;
 const SITE_CSS = `*{box-sizing:border-box}html{font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#17243b;background:#f4f6fa}body{margin:0;min-height:100vh;line-height:1.55;--accent:#166c79;--paper:#fff;--ink:#182b40;--muted:#526779}body.dark{background:#101a29;--paper:#18283a;--ink:#f5f8fc;--muted:#b8c9db;--accent:#64d5c5;color:var(--ink)}body.blue{--accent:#2858ad}body.purple{--accent:#8253a5}body.green{--accent:#397a49}header{display:flex;align-items:center;justify-content:space-between;gap:1rem;padding:1rem clamp(1rem,5vw,3rem);background:var(--paper);color:var(--ink);border-bottom:1px solid #8193a333}header strong{font-size:.92rem;letter-spacing:.01em}main{max-width:1050px;margin:auto;padding:clamp(1.5rem,6vw,4rem) clamp(1rem,5vw,3rem)}.hero{padding:clamp(1.5rem,5vw,3rem) 0;border-bottom:1px solid #8193a344}h1{font-size:clamp(2rem,6vw,3.25rem);line-height:1.13;margin:0 0 1rem;color:var(--ink);overflow-wrap:anywhere;letter-spacing:-.035em}h2{font-size:1.28rem;margin:0 0 .5rem;color:var(--ink)}p{color:var(--muted);margin:.25rem 0 1rem;overflow-wrap:anywhere}.accent{color:var(--accent);font-weight:650}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:1rem;margin-top:1.3rem}.card{background:var(--paper);border:1px solid #8193a344;border-radius:12px;padding:1.25rem;min-width:0}footer{padding:1rem clamp(1rem,5vw,3rem);color:var(--muted);border-top:1px solid #8193a344;font-size:.85rem}.hello{display:grid;place-items:center;min-height:100vh}.hello main{text-align:center;background:var(--paper);border-radius:18px;border:1px solid #8193a344;padding:2rem;max-width:min(90%,560px)}.hello h1{margin-bottom:.4rem}.hello p{margin:0}`;
 const SITE_HASH="sha256-daeaezVoS9WIM/UcGFy9gvEyUNEAFXy3+x29P5siGVg=";
 const esc=s=>String(s).replace(/[&<>"']/g,x=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[x]);
 const clean=s=>String(s||"").trim().replace(/\s+/g," ");
 const blank=()=>({enabled:false,notes:[]});
 function read(){
  try{
   const raw=localStorage.getItem(KEY);
   if(!raw)return blank();
   const value=JSON.parse(raw);
   if(!value||!Array.isArray(value.notes))return blank();
   return {enabled:value.enabled===true,notes:value.notes.filter(n=>n&&typeof n.text==="string"&&n.text.trim()&&n.text.length<=NOTE_LIMIT).slice(0,LIMIT).map(n=>({text:n.text,at:Number.isFinite(n.at)?n.at:0}))};
  }catch{return {...blank(),unavailable:true}}
 }
 function write(value){
  try{localStorage.setItem(KEY,JSON.stringify({enabled:!!value.enabled,notes:value.notes}));return true}catch{return false}
 }
 function setEnabled(enabled){const s=read();if(s.unavailable)return false;s.enabled=!!enabled;return write(s)}
 function clear(){const s=read();if(s.unavailable)return false;s.notes=[];return write(s)}
 function remember(note){
  const s=read();if(s.unavailable)return "Device storage is unavailable in this browser.";
  if(!s.enabled)return "Device memory is off. Enable Use device memory above the conversation, then ask me to remember that again.";
  const text=clean(note);
  if(!text||text.length>NOTE_LIMIT)return "Use a note between 1 and 300 characters.";
  // Do not retain likely passwords or credentials as personal notes.
  if(/\b(?:password|passcode|api[ -]?key|secret key|access token|private key|social security number|credit card number)\b/i.test(text))return "I will not save passwords, access tokens or other secrets as device memory.";
  // Explicit identity updates replace older name notes so recall stays current.
  const name=/^my name is\s+/i.test(text);
  let notes=s.notes.filter(n=>n.text.toLowerCase()!==text.toLowerCase()&&!(name&&/^my name is\s+/i.test(n.text)));
  if(notes.length>=LIMIT)return "Device memory is full. Forget an old note before adding another.";
  notes.unshift({text,at:Date.now()});
  return write({enabled:true,notes})?"Saved to memory on this device: "+text:"Could not save to device storage.";
 }
 function forget(term){
  const s=read();if(s.unavailable)return "Device storage is unavailable.";
  const t=clean(term).replace(/[.!?]+$/,"").toLowerCase();
  if(!t)return "Specify which note to forget.";
  if(/^(?:all|everything|all memories|all notes|all my memories)$/.test(t))return "Use Clear device memory above the conversation to confirm deleting all device notes.";
  const notes=s.notes.filter(n=>t==="my name"||t==="name"?!/^my name is\s+/i.test(n.text):!n.text.toLowerCase().includes(t));
  const count=s.notes.length-notes.length;if(!count)return "No matching saved device note was found.";
  return write({...s,notes})?"Removed "+count+" matching device note"+(count===1?".":"s."):"Could not update device storage.";
 }
 const STOP=new Set("what where when which how who why can could would should please tell show about does did is are was were the and for with you your my me have has from that this".split(" "));
 function tokens(t){return new Set((t.toLowerCase().match(/[a-z0-9]{3,}/g)||[]).filter(w=>!STOP.has(w)))}
 function relevant(question){
  const s=read();if(!s.enabled||s.unavailable)return [];
  const wanted=tokens(question);if(!wanted.size)return [];
  return s.notes.map(n=>({text:n.text,score:[...tokens(n.text)].filter(w=>wanted.has(w)).length})).filter(n=>n.score>0).sort((a,b)=>b.score-a.score).slice(0,3).map(n=>n.text);
 }
 function context(question){const notes=relevant(question);return notes.map(x=>"- "+x).join("\n").slice(0,450)}
 function memoryRoute(question){
  const q=clean(question);let m;
  if((m=q.match(/^(?:please\s+)?remember(?:\s+that)?\s+(.+)$/i)))return remember(m[1].replace(/[.!?]+$/,""));
  if((m=q.match(/^(?:please\s+)?forget\s+(.+)$/i)))return forget(m[1]);
  if(/^(?:what do you remember(?: about me)?|show(?: me)? (?:my |your )?(?:saved )?(?:memories|notes|device memory)|list(?: my)? (?:saved )?memories|what have you remembered)[?.!]*$/i.test(q)){
   const s=read();return !s.enabled?"Device memory is off. Enable Use device memory to read saved notes.":s.notes.length?"Your device notes:\n"+s.notes.map((n,i)=>(i+1)+". "+n.text).join("\n"):"No notes have been saved on this device yet.";
  }
  if(/^(?:what(?:'s| is) my name|do you remember my name|who am i)[?.!]*$/i.test(q)){
   const s=read();const note=s.enabled&&s.notes.find(n=>/^my name is\s+/i.test(n.text));
   return note?"Your saved name is "+note.text.replace(/^my name is\s+/i,"")+".":s.enabled?"I don't have your name saved on this device. Say: Remember my name is …":"Device memory is off. Enable Use device memory if you want me to remember your name.";
  }
  if((m=q.match(/^my name is\s+(.+?)[.!]?$/i))&&read().enabled)return remember("my name is "+m[1]);
  if((m=q.match(/^(?:what do you remember about|recall|look up in my memory)\s+(.+?)[?.!]*$/i))){
   const notes=relevant(m[1]);return notes.length?"Matching device notes:\n"+notes.join("\n"):"No matching enabled device notes.";
  }
  return null;
 }
 function spec(question){
  const q=clean(question);
  const starter=/^(?:please\s+)?(?:(?:can|could|would|will) you\s+|i (?:want|would like) you to\s+)?(?:please\s+)?(?:write|create|generate|build|make|design|produce|code)\s+(?:me\s+|for me\s+)?(?:an?\s+|the\s+)?/i;
  const match=q.match(starter);if(!match)return null;
  let tail=q.slice(match[0].length);
  if(!/^(?:(?:simple|basic|minimal|static|responsive|modern|small|one-page|single-page|sample|demo|html(?:\/css)?|dark|light|blue|purple|green|hello world|login|interactive|dynamic|e-commerce|shopping|database)\s+){0,8}(?:website|web site|webpage|web page|site(?!\s+(?:map|plan|survey)\b)|landing page|portfolio(?: site)?|html(?: file| page| code)?)(?:\b|$)/i.test(tail))return null;
  const theme=/(?:^|\s)(dark|blue|purple|green)(?:\s|$)/i.exec(tail)?.[1]?.toLowerCase()||"light";
  tail=tail.replace(/\s*(?:[,;]?\s+(?:and|then)\s+(?:display|show|render|preview|open)(?:\s+(?:it|the (?:website|page|site)))?(?:\s+(?:here|in (?:the |this )?chat))?)(?:\s+please)?[.!?]*$/i,"").replace(/[.!?]+$/,"").trim();
  if(/\b(?:hello world|hello, world)\b/i.test(tail)&&! /\b(?:login|payment|interactive|javascript|database|form|calculator|game|store|shop)\b/i.test(tail)){
   if(!/\b(?:for|about|with|include)\b/i.test(tail.replace(/\bwith hello(?:,)? world\b/i,"")))return {kind:"hello",title:"Hello World",theme};
  }
  if(/\b(?:login|sign.in|checkout|payment|interactive|dynamic|javascript|database|form|calculator|game|store|shopping cart|dashboard|live data|api|e-commerce)\b/i.test(tail))return {kind:"unsupported"};
  const named=tail.match(/\b(?:called|named|titled)\s+(.+)$/i)||tail.match(/\b(?:for|about)\s+(.+)$/i);
  if(!named)return {kind:"clarify"};
  const title=clean(named[1].replace(/^["']|["']$/g,"")).slice(0,100);
  if(!title)return {kind:"clarify"};
  const kind=/\bportfolio\b/i.test(tail)?"portfolio":/\blanding page\b/i.test(tail)?"landing":"site";
  return {kind,title,theme};
 }
 function html(item){
  if(!item||!["hello","site","landing","portfolio"].includes(item.kind)||typeof item.title!=="string")throw Error("Invalid local website specification.");
  const title=esc(item.title.slice(0,100)),theme=["dark","blue","purple","green"].includes(item.theme)?item.theme:"light";
  let body;
  if(item.kind==="hello")body='<body class="hello '+theme+'"><main><h1>Hello World!</h1><p>Welcome to my website.</p></main></body>';
  else{
   const section=item.kind==="portfolio"?["About","Selected work","Contact"]:item.kind==="landing"?["Overview","Highlights","Next steps"]:["About","What we offer","Contact"];
   body='<body class="'+theme+'"><header><strong>'+title+'</strong></header><main><section class="hero"><h1>'+title+'</h1><p class="accent">'+(item.kind==="portfolio"?"Portfolio":item.kind==="landing"?"Welcome":"Welcome to "+title)+'</p></section><section class="cards">'+section.map(t=>'<article class="card"><h2>'+esc(t)+'</h2><p>Add your content here.</p></article>').join("")+'</section></main><footer>'+title+'</footer></body>';
  }
  return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \''+SITE_HASH+'\'; base-uri \'none\'; form-action \'none\'; object-src \'none\'; frame-src \'none\'"><title>'+title+'</title><style>'+SITE_CSS+'</style></head>'+body+'</html>';
 }
 function route(question){
  const memory=memoryRoute(question);if(memory!==null){update();return {mode:"browser_tool",answer:memory,freshness:"browser_memory"}}
  const website=spec(question);if(!website)return null;
  if(website.kind==="clarify")return {mode:"browser_tool",answer:"What should your website be called or about? For example: Build a portfolio website for Rohan."};
  if(website.kind==="unsupported")return {mode:"browser_tool",answer:"The offline website composer creates static HTML/CSS pages, not interactive JavaScript apps, login systems, or databases. Ask browser AI to write code as text, or use your independent server's programming lab for a custom project."};
  return {mode:"browser_tool",answer:website.kind==="hello"?"I created a local Hello World website. You can preview, copy or download its HTML.":"I assembled a static website starter for "+website.title+". It has downloadable HTML source and placeholder sections for your own content.",artifacts:[{kind:"browser_website",spec:website}],freshness:"browser_website"};
 }
 function attach(b,item){
  const content=html(item.spec),panel=document.createElement("section");panel.className="web-preview";
  const top=document.createElement("div");top.className="web-preview-head";const h=document.createElement("h3");h.textContent="Local website preview";
  const download=document.createElement("a");download.className="button quiet";download.download="index.html";download.href="data:text/html;charset=utf-8,"+encodeURIComponent(content);download.textContent="Download HTML";top.append(h,download);
  const frame=document.createElement("iframe");frame.setAttribute("sandbox","");frame.setAttribute("referrerpolicy","no-referrer");frame.title="Isolated offline static website preview";frame.srcdoc=content;
  const details=document.createElement("details");details.className="web-source";const summary=document.createElement("summary");summary.textContent="View HTML source";
  const pre=document.createElement("pre");pre.textContent=content;
  const copy=document.createElement("button");copy.type="button";copy.className="quiet";copy.textContent="Copy HTML";copy.onclick=async()=>{try{await navigator.clipboard.writeText(content);copy.textContent="Copied"}catch{copy.textContent="Select and copy source manually"}};
  details.append(summary,copy,pre);const foot=document.createElement("small");foot.textContent="Local static HTML/CSS · no scripts, forms or external assets · download to keep.";
  panel.append(top,frame,details,foot);b.append(panel);
 }
 function update(){
  if(typeof document==="undefined"||!document.getElementById)return;
  const s=read(),toggle=document.getElementById("browserDeviceMemory"),status=document.getElementById("browserWorkspaceStatus"),remove=document.getElementById("browserMemoryClear");
  if(toggle){toggle.checked=s.enabled;toggle.disabled=!!s.unavailable}
  if(status)status.textContent=s.unavailable?"Device memory unavailable · local website composer ready":"Local websites ready · device memory "+(s.enabled?"on":"off")+" · "+s.notes.length+" saved notes";
  if(remove)remove.disabled=!!s.unavailable||!s.notes.length;
 }
 function setup(){
  if(typeof document==="undefined"||!document.getElementById)return;
  const toggle=document.getElementById("browserDeviceMemory"),remove=document.getElementById("browserMemoryClear");
  if(toggle)toggle.onchange=()=>{if(toggle.checked&&!confirm("Store selected personal notes on this browser/device? They are not encrypted and anyone with this browser profile may be able to access them. Do not save confidential workplace data or credentials. Server history is separate.")){update();return}if(!setEnabled(toggle.checked)&&typeof notice==="function")notice("Device storage unavailable.");update()};
  if(remove)remove.onclick=()=>{if(confirm("Clear all saved Aiden notes on this device? This does not erase server history.")){if(!clear()&&typeof notice==="function")notice("Could not clear device memory.");update()}};
  if(typeof window!=="undefined"&&window.addEventListener)window.addEventListener("storage",e=>{if(e.key===KEY||e.key===null)update()});
  update();
 }
 globalThis.AidenBrowserWorkspace={read,setEnabled,remember,forget,clear,context,route,spec,html,attach,update,setup};
 setup();
})();
