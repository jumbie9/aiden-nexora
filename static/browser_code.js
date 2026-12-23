/* Model-generated source is a draft, not executable application content.
   No eval, JS execution, shell access, server history or automatic download. */
(function(){
 const TYPES={python:"py",javascript:"js",html:"html",css:"css",json:"json",typescript:"ts",java:"java",csharp:"cs",cpp:"cpp",sql:"sql",bash:"sh",text:"txt"};
 function language(question,workspace){
  if(workspace?.artifacts?.length||workspace?.freshness==="browser_memory")return null;
  if(workspace?.code_language)return workspace.code_language;
  if(workspace&&!/\b(?:html|code|custom|source)\b/i.test(question))return null;
  const q=String(question).trim();
  if(!/^(?:please\s+)?(?:(?:can|could|would|will) you\s+|i (?:want|would like) you to\s+)?(?:please\s+)?(?:write|create|generate|build|make|design|produce|code|draft)\b/i.test(q))return null;
  const tests=[["html",/\b(?:html|website|webpage|web page|web app|landing page)\b/i],["typescript",/\btypescript\b/i],["javascript",/\b(?:javascript|node\.js)\b/i],["python",/\bpython\b/i],["css",/\bcss\b/i],["json",/\bjson\b/i],["java",/\bjava\b/i],["csharp",/\bc#(?:\s|$)|\bcsharp\b/i],["cpp",/\bc\+\+(?:\s|$)|\bcpp\b/i],["sql",/\bsql\b/i],["bash",/\b(?:bash|shell script)\b/i]];
  // Require a source/task indicator, rather than a mere mention of a language.
  if(!/\b(?:code|script|program|function|file|example|class|app|application|website|webpage|web page|web app|query|html|css|json|calculator)\b|\b(?:python|javascript|typescript|java|sql|bash)\s+to\b/i.test(q))return null;
  for(const [lang,re] of tests)if(re.test(q))return lang;
  return null;
 }
 function extract(answer){
  const text=typeof answer==="string"?answer.trim():"";
  const blocks=[...text.matchAll(/```[^\n]*\n([\s\S]*?)```/g)];
  if(blocks.length!==1||!blocks[0][1].trim())return null;
  // Preserve actual source including indentation; ignore any surrounding prose.
  return blocks[0][1].replace(/\n$/,"");
 }
 async function route(question,workspace,chat=globalThis.AidenBrowserChat){
  const lang=language(question,workspace);if(!lang)return null;
  const result=(answer,artifacts=[])=>({mode:"browser_tool",answer,artifacts,freshness:"browser_code"});
  if(!chat?.ready())return result("Load Browser AI first, then resend this programming request. Compact is smaller; Balanced needs more memory. No server or paid provider is used.");
  const generated=await chat.generateCode(question,lang);
  const code=extract(generated.answer);
  if(!code)return result("The model did not return a complete fenced source file. Try requesting a shorter program. This is the unverified raw model output:\n"+generated.answer);
  const checks=[];
  if(lang==="json"){try{JSON.parse(code);checks.push("JSON syntax parses.")}catch{checks.push("JSON parsing failed.")}}
  const incomplete=generated.finish!=="stop";
  return result("I drafted "+lang.toUpperCase()+" source on this device. "+(incomplete?"The model did not report a normal stop; the draft may be incomplete. ":"")+"Review before running: no execution or correctness testing was performed."+(checks.length?" "+checks.join(" "):""),[{kind:"browser_code",language:lang,code,incomplete}]);
 }
 function attach(b,a){
  if(!Object.hasOwn(TYPES,a.language)||typeof a.code!=="string"||a.code.length>12000)return;
  const panel=document.createElement("section");panel.className="web-preview";
  const bar=document.createElement("div");bar.className="web-preview-head";
  const title=document.createElement("h3");title.textContent="Model-drafted source · "+a.language.toUpperCase();
  const copy=document.createElement("button");copy.type="button";copy.className="quiet";copy.textContent="Copy source";copy.onclick=async()=>{try{await navigator.clipboard.writeText(a.code);copy.textContent="Copied"}catch{copy.textContent="Select source to copy"}};
  const download=document.createElement("a");download.download="aiden_draft."+TYPES[a.language];download.href="data:text/plain;charset=utf-8,"+encodeURIComponent(a.code);download.textContent="Download source";download.onclick=e=>{if(!confirm("Save unreviewed model-generated source? Review it before running or deploying it."))e.preventDefault()};
  bar.append(title,copy,download);
  const pre=document.createElement("pre");pre.className="code-draft-source";pre.textContent=a.code;
  const note=document.createElement("small");note.textContent=(a.incomplete?"Possibly incomplete · ":"")+"Not executed. HTML and scripts are shown as source only. Download does not run the file.";
  panel.append(bar,pre,note);b.append(panel);
 }
 globalThis.AidenBrowserCode={language,extract,route,attach};
})();
