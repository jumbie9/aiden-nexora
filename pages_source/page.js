/* Static GitHub Pages host. No server API, no external inference fallback. */
const $=id=>document.getElementById(id);
let busy=false,noticeTimer;
function notice(text){$("notice").textContent=text;clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>$("notice").textContent="",6500)}
async function api(){throw Error("This standalone edition has no server API.")}
function refresh(){$("provider").textContent=window.AidenBrowserChat?.label()||"Local tools"}
function bubble(who,text){
 document.querySelector(".welcome")?.remove();const b=document.createElement("div");b.className="bubble "+(who==="You"?"user":"assistant");const label=document.createElement("strong");label.textContent=who;b.append(label,document.createTextNode(text));$("messages").append(b);return b;
}
function scroll(){$("messages").scrollTop=$("messages").scrollHeight}
async function send(forceImage=false){
 const q=$("question").value.trim();if(!q||busy)return;busy=true;$("send").disabled=$("image").disabled=true;$("presence").textContent="Working…";$("question").value="";bubble("You",q);scroll();
 try{
  if(!globalThis.AidenBrowserImages||!globalThis.AidenBrowserWorkspace)throw Error("Local tools did not load. Refresh the page and verify all files were uploaded.");
  const neural=globalThis.AidenVisionMini?.request(q,forceImage);
  if(neural!==null&&neural!==undefined){
   if(!neural)throw Error("Specify a tree, forest, mountains or sunset.");
   const generated=await AidenVisionMini.generate(neural),b=bubble("Aiden","Vision Mini neural illustration · native 96 × 64, upscaled to 768 × 512 · seed "+generated.seed);
   const img=document.createElement("img");img.src=generated.png;b.append(AidenBrowserImages.attach(img,true));return;
  }
  const image=globalThis.AidenBrowserImages.route(q,forceImage,{available:false,provider:"none"});
  if(image?.mode==="browser_illustration"){const b=bubble("Aiden","Here is your locally drawn illustration.");const img=document.createElement("img");img.src=globalThis.AidenBrowserImages.render(image.spec,image.prompt);b.append(globalThis.AidenBrowserImages.attach(img,true));}
  else if(image){bubble("Aiden",image.answer)}
  else{
   const local=globalThis.AidenBrowserWorkspace.route(q);
   const work=await globalThis.AidenBrowserCode?.route(q,local)||local;
   if(work){const b=bubble("Aiden",work.answer);for(const a of work.artifacts||[])if(a.kind==="browser_website")globalThis.AidenBrowserWorkspace.attach(b,a);else if(a.kind==="browser_code")globalThis.AidenBrowserCode.attach(b,a);}
   else if(window.AidenBrowserChat?.ready()){const r=await window.AidenBrowserChat.reply(q);bubble("Aiden",r.answer);}
   else{bubble("Aiden","Local website, image and memory tools are ready. Load Browser AI above to ask general conversation questions; no cloud fallback is available.")}
  }
 }catch(e){bubble("Aiden",e.message||"Could not complete this request.")}
 finally{busy=false;$("send").disabled=$("image").disabled=false;$("presence").textContent="Ready";scroll();$("question").focus();refresh()}
}
$("chatForm").onsubmit=e=>{e.preventDefault();send()};
$("image").onclick=()=>send(true);
$("question").onkeydown=e=>{if(e.key==="Enter"&&!e.shiftKey&&!e.isComposing){e.preventDefault();$("chatForm").requestSubmit()}};
for(const button of document.querySelectorAll(".example"))button.onclick=()=>{$("question").value=button.dataset.prompt;$("question").focus()};
$("newChat").onclick=()=>{if(busy)return;$("messages").replaceChildren();notice("View cleared. Device notes and loaded model context are unchanged.")};
refresh();
