/* Browser image intents and a small, deterministic, offline nature illustrator.
   No model download, remote calls, injected markup or executable model output. */
(function(){
 const NOUN="(?:image|picture|illustration|photo|artwork|painting|drawing|render)";
 const prefix=/^\s*(?:please\s+)?(?:(?:can|could|would|will)\s+you\s+|i(?:'d| would)\s+like\s+you\s+to\s+|i\s+want\s+you\s+to\s+)?(?:please\s+)?/i;
 const command=new RegExp("^(?:generate|create|make|produce|draw|design|paint|render|sketch)\\s+(?:for\\s+me\\s+|me\\s+)?(?:an?\\s+|the\\s+)?((?:realistic|photorealistic|cinematic|cartoon|digital|detailed|beautiful|futuristic)\\s+)?"+NOUN+"(?:\\s+for\\s+me)?\\b","i");
 const bare=new RegExp("^(?:an?\\s+)?"+NOUN+"\\s+(?:of|showing|depicting)\\s+","i");
 const repair={genrate:"generate",generte:"generate",genarate:"generate",gernerate:"generate",creat:"create",ceate:"create",iamge:"image",imge:"image",imgae:"image",picutre:"picture",pictur:"picture",ilustration:"illustration"};
 function extract(question,force=false){
  const raw=String(question).trim();if(!raw)return force?"":null;
  let core=raw.replace(prefix,"").replace(/\b[a-z]+\b/gi,(m,i)=>i<25?(repair[m.toLowerCase()]||m):m);
  if(/^(?:how|why|what|when|where|which|do not|don't|can you explain)\b/i.test(core)&&!force)return null;
  const c=core.match(command),b=core.match(bare),d=core.match(/^(?:draw|paint|sketch)\s+(?:me\s+)?(?=(?:an?|the|some)\s+)(?!an?\s+(?:conclusion|comparison|analogy|distinction|inference|parallel|blank)\b)(.+)/i);
  let result;
  if(c){
   const rest=core.slice(c[0].length).replace(/^[ ?!.:]+|[ ?!.:]+$/g,"");
   if(/^(?:generation|generator|processing|recognition|classification|search|api|model|file|format)\b/i.test(rest))return force?raw:null;
   result=(c[1]||"")+(c[0].match(/\bphoto\b/i)?"photo of ":"")+rest.replace(/^(?:of|showing|depicting)\s+/i,"");
  }else if(b)result=(/\bphoto\b/i.test(b[0])?"photo of ":"")+core.slice(b[0].length);
  else if(d)result=d[1];else if(force)result=raw;else return null;
  return result.replace(/^[ ?!.:]+|[ ?!.:]+$/g,"").replace(/\b(a|the) tre\b/gi,"$1 tree");
 }
 // This is a limited procedural tool, not a general prompt-to-image model.
 // Decline unsupported subjects or details rather than silently drawing the wrong thing.
 function scene(prompt){
  const p=prompt.toLowerCase().trim().replace(/\s+/g," ");
  const m=p.match(/^(?:(?:a|an|the|some) )?(?:(beautiful|simple|cartoon|green|autumn|fall|snowy|pine|oak|large|tall) )?(tree|trees|forest|mountain|mountains|sunset|sunrise)(?: (?:at|in|during) (?:the )?(night|dusk|sunset|sunrise|morning|winter|autumn|fall|daylight))?$/);
  if(!m)return null;
  return {kind:m[2],style:m[1]||"",time:m[3]||""};
 }
 function route(question,force,backend){
  const prompt=extract(question,force);
  if(prompt===null)return null;
  if(!prompt)return {mode:"browser_image_message",answer:"What would you like me to draw?"};
  if(backend?.available&&["local","independent"].includes(backend.provider))return {mode:"browser_image_engine",prompt,provider:backend.provider,model:backend.model||""};
  const spec=scene(prompt);
  if(spec)return {mode:"browser_illustration",prompt,spec};
  return {mode:"browser_image_message",answer:"My browser chat model cannot create that image. Without a connected image-generation engine, I can draw simple trees, forests, mountains, sunsets and sunrises as local illustrations. Connect your independent image engine for custom or photorealistic images. No external AI provider was contacted."};
 }
 function random(seed){let n=2166136261;for(const c of seed)n=Math.imul(n^c.charCodeAt(0),16777619);return ()=>{n=(Math.imul(n,1664525)+1013904223)|0;return (n>>>0)/4294967296}}
 function render(spec,prompt){
  const cv=document.createElement("canvas");cv.width=768;cv.height=512;
  const c=cv.getContext("2d");if(!c)throw Error("This browser could not initialize its local illustration canvas.");
  const W=cv.width,H=cv.height,r=random(prompt.toLowerCase());
  const night=spec.time==="night",warm=["sunset","sunrise","dusk"].includes(spec.time)||["sunset","sunrise"].includes(spec.kind),winter=spec.style==="snowy"||spec.time==="winter",fall=["autumn","fall"].includes(spec.style)||["autumn","fall"].includes(spec.time);
  const palette=night?["#102038","#3b5369","#b9cad5","#304c62","#1e3848","#112b36"]:warm?["#664575","#f5b283","#ffe4a6","#b37178","#6f7779","#344d47"]:winter?["#9ec2df","#f4e7da","#fff7dc","#9cb8c6","#dde6e7","#bfcdd4"]:["#8bbbd7","#f4e5be","#fff5c6","#739e9b","#6f9e83","#375e47"];
  const sky=c.createLinearGradient(0,0,0,H);sky.addColorStop(0,palette[0]);sky.addColorStop(1,palette[1]);c.fillStyle=sky;c.fillRect(0,0,W,H);
  function circle(x,y,rad,color){c.fillStyle=color;c.beginPath();c.arc(x,y,rad,0,Math.PI*2);c.fill()}
  function hill(y,amp,color){c.fillStyle=color;c.beginPath();c.moveTo(0,H);c.lineTo(0,y);for(let x=0;x<=W;x+=8)c.lineTo(x,y+Math.sin(x/95+amp*.09)*amp+Math.sin(x/33)*amp*.15);c.lineTo(W,H);c.closePath();c.fill()}
  circle(592,warm?225:112,53,palette[2]);
  if(night){for(let i=0;i<110;i++)circle(r()*W,r()*265,r()*.95+.25,"#d3dce2");circle(608,95,48,palette[0])}
  else{c.globalAlpha=.45;for(let i=0;i<8;i++){const x=r()*W,y=50+r()*135;for(let j=0;j<4;j++){c.beginPath();c.ellipse(x+j*18,y-Math.sin(j)*8,31,10+4*r(),0,0,Math.PI*2);c.fillStyle="#fff6e5";c.fill()}}c.globalAlpha=1}
  if(["mountain","mountains"].includes(spec.kind)){
    for(let i=0;i<5;i++){const x=40+i*173,peak=95+r()*95,base=365,half=150+r()*45;c.beginPath();c.moveTo(x-half,base);c.lineTo(x,peak);c.lineTo(x+half,base);c.closePath();c.fillStyle=i%2?palette[3]:palette[4];c.fill();c.beginPath();c.moveTo(x-40,peak+65);c.lineTo(x,peak);c.lineTo(x+42,peak+65);c.lineTo(x+12,peak+49);c.lineTo(x-5,peak+58);c.closePath();c.fillStyle="#f2eee4";c.fill()}
  }
  hill(322,29,palette[3]);hill(366,23,palette[4]);hill(444,23,palette[5]);
  function tree(x,y,s,isPine=false){
   c.save();c.translate(x,y);c.scale(s,s);
   c.fillStyle=night?"#17252c":"#5e4030";c.beginPath();c.moveTo(-19,4);c.quadraticCurveTo(-9,-83,-12,-175);c.lineTo(7,-185);c.quadraticCurveTo(4,-84,18,4);c.closePath();c.fill();
   const colors=night?["#1b3740","#24464b","#42616a"]:fall?["#9f563c","#ba7541","#d5a15a"]:winter?["#42636a","#729394","#cbdcda"]:["#365c49","#487956","#729765"];
   if(isPine){for(let j=0;j<5;j++){let top=-237+j*40,ww=35+j*14;c.fillStyle=colors[j%3];c.beginPath();c.moveTo(0,top);c.lineTo(-ww,top+85);c.lineTo(ww,top+85);c.closePath();c.fill()}}
   else{
    c.strokeStyle=night?"#17252c":"#5e4030";c.lineCap="round";
    for(let j=0;j<8;j++){const side=j%2?1:-1;const x2=side*(48+r()*54),y2=-138-j*9;c.lineWidth=9-j*.56;c.beginPath();c.moveTo(0,-48-j*12);c.quadraticCurveTo(x2*.38,-106-j*8,x2,y2);c.stroke()}
    // Layer irregular crown masses, then leaf-sized detail around the edges.
    for(let i=0;i<54;i++){const a=r()*Math.PI*2,d=Math.sqrt(r()),xx=Math.cos(a)*115*d,yy=-180+Math.sin(a)*75*d;circle(xx,yy,20+r()*24,colors[i%3])}
    c.globalAlpha=.6;for(let i=0;i<260;i++){const a=r()*Math.PI*2,d=Math.sqrt(r()),xx=Math.cos(a)*126*d,yy=-183+Math.sin(a)*83*d;circle(xx,yy,1.5+r()*4,colors[Math.floor(r()*3)])}c.globalAlpha=1;
   }
   c.restore();
  }
  if(spec.kind==="forest"||spec.kind==="trees"){
   for(let i=0;i<17;i++)tree(i*50-10,407+r()*17,.29+r()*.25,true);
   for(let i=0;i<7;i++)tree(65+i*110,470+r()*10,.65+r()*.25,spec.style==="pine");
  }else if(spec.kind==="tree"){c.fillStyle=night?"#14252d":"#2a4636";c.globalAlpha=.25;c.beginPath();c.ellipse(383,465,145,16,0,0,Math.PI*2);c.fill();c.globalAlpha=1;tree(373,462,1.35,spec.style==="pine")}
  // Sparse foreground grasses; snowy scenes use small snow marks instead.
  c.strokeStyle=winter?"#eaf1f0":night?"#29454c":"#92a26b";c.globalAlpha=.42;
  for(let i=0;i<170;i++){const x=r()*W,y=460+r()*52;c.lineWidth=.7+r();c.beginPath();c.moveTo(x,y);c.lineTo(x+(r()-.5)*6,y-2-r()*8);c.stroke()}c.globalAlpha=1;
  return cv.toDataURL("image/png");
 }
 function attach(img,includeDownload=true){
  const value=img.getAttribute("src");if(!value||!/^data:image\/png;base64,[A-Za-z0-9+/=]+$/.test(value))return img;
  const frame=document.createElement("div");frame.className="aiden-image-frame browser-illustration";img.alt="Locally generated nature illustration";frame.append(img);
  if(includeDownload){const row=document.createElement("div");row.className="image-inline-actions";const a=document.createElement("a");a.className="button quiet";a.href=value;a.download="Aiden-illustration.png";a.textContent="Download PNG";row.append(a);frame.append(row)}
  return frame;
 }
 globalThis.AidenBrowserImages={extract,scene,route,render,attach};
 const status=typeof document!=="undefined"?document.getElementById?.("browserImageStatus"):null;
 if(status)status.textContent="Local image tool ready · simple illustrated PNG scenes";
})();
