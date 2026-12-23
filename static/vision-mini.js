/* Aiden Vision Mini: real learned conditional neural generation, fixed local
   weights only. No SDK, external inference, WebGPU requirement or executable models. */
(function(root){
 "use strict";
 const SUBJECTS=["tree","forest","mountains","sunset"],TIMES=["day","dusk","night"],W=96,H=64,DIMS=[9,96,96,32],PIXELS=W*H*3;
 const base=typeof document!=="undefined"&&document.currentScript?.src?new URL(".",document.currentScript.src):null;
 let manifestPromise=null;const cache=new Map();
 function parse(prompt){
  if(typeof prompt!=="string")return null;
  const q=prompt.trim().toLowerCase().replace(/[.!?]+$/,"").replace(/\s+/g," ");
  const m=q.match(/^(?:(?:a|an|the|some)\s+)?(?:(simple|beautiful|pine)\s+)?(tree|forest|trees|mountain|mountains|sunset)(?:\s+(?:at|in|during)\s+(?:the\s+)?(day|daylight|morning|dusk|sunset|night))?$/);
  if(!m||m[1]==="pine"&&!["forest","trees"].includes(m[2]))return null;
  const subject=m[2]==="trees"?"forest":m[2]==="mountain"?"mountains":m[2];
  const time=m[3]==="night"?"night":m[3]==="dusk"||m[3]==="sunset"||(!m[3]&&subject==="sunset")?"dusk":"day";
  return {subject,time};
 }
 function request(q,force=false){
  if(typeof q!=="string")return null;
  const p=q.trim().match(/^(?:(?:please|can you|could you)\s+)?(?:generate|create|make|draw|render|produce)\s+(?:(?:me|for me)\s+)?(?:(?:an?|the)\s+)?(?:neural|model[- ]generated)\s+(?:image|illustration|picture)(?:\s+(?:of|showing|depicting))?\s*(.*)$/i);
  if(p)return p[1].trim();
  return force&&/^neural\s*:/i.test(q)?q.replace(/^neural\s*:/i,"").trim():null;
 }
 function features(time,seed){
  if(!TIMES.includes(time)||!Number.isSafeInteger(seed)||seed<0||seed>4294967295)throw Error("Invalid neural image controls.");
  const x=new Float32Array(9);x[TIMES.indexOf(time)]=1;
  // Mulberry32, deterministic unsigned 32-bit seed (including zero).
  let n=seed>>>0;
  for(let i=3;i<9;i++){n=(n+0x6D2B79F5)>>>0;let t=n;t=Math.imul(t^(t>>>15),t|1);t^=t+Math.imul(t^(t>>>7),t|61);x[i]=2*(((t^(t>>>14))>>>0)/4294967296)-1}
  return x;
 }
 const expectedArrays=()=>[DIMS[0]*DIMS[1],DIMS[1],DIMS[1]*DIMS[2],DIMS[2],DIMS[2]*DIMS[3],DIMS[3],PIXELS,DIMS[3]*PIXELS];
 function validateManifest(m){
  if(!m||m.schema!==1||m.id!=="aiden-vision-mini-v1"||m.width!==W||m.height!==H||m.encoding!=="int16-le-per-tensor-scale"||!Array.isArray(m.models)||m.models.length!==4)throw Error("Invalid Vision Mini model catalog.");
  const seen=new Set(),size=expectedArrays().reduce((a,b)=>a+b,0)*2;
  for(const r of m.models){
   if(!r||!SUBJECTS.includes(r.subject)||seen.has(r.subject)||r.id!=="aiden-vision-"+r.subject+"-v1"||r.weight_file!=="vision-mini-"+r.subject+"-v1.i16"||r.bytes!==size||!Array.isArray(r.dims)||r.dims.join(",")!==DIMS.join(",")||!Array.isArray(r.scales)||r.scales.length!==8||r.scales.some(x=>typeof x!=="number"||!Number.isFinite(x)||x<=0||x>1)||!/^[a-f0-9]{64}$/.test(r.sha256))throw Error("Invalid or unsupported Vision Mini model entry.");
   seen.add(r.subject);
  }
  return m;
 }
 async function hash(buffer){
  if(!root.crypto?.subtle)throw Error("Vision Mini requires HTTPS or localhost for model integrity checks.");
  return Array.from(new Uint8Array(await root.crypto.subtle.digest("SHA-256",buffer)),x=>x.toString(16).padStart(2,"0")).join("");
 }
 async function decode(buffer,record){
  if(!(buffer instanceof ArrayBuffer)||buffer.byteLength!==record.bytes||await hash(buffer)!==record.sha256)throw Error("Model integrity check failed. Re-upload the original Vision model files.");
  const view=new DataView(buffer);let offset=0;
  return expectedArrays().map((n,i)=>{const a=new Float32Array(n);for(let j=0;j<n;j++,offset+=2)a[j]=view.getInt16(offset,true)*record.scales[i];return a});
 }
 async function catalog(){
  if(!base)throw Error("Vision Mini asset location unavailable.");
  if(!manifestPromise)manifestPromise=(async()=>{const r=await fetch(new URL("vision-mini-v1.json",base),{cache:"no-cache",credentials:"same-origin"});if(!r.ok)throw Error("Vision Mini catalog is missing. Upload all upgrade files.");const s=await r.text();if(s.length>20000)throw Error("Model catalog too large.");return validateManifest(JSON.parse(s))})().catch(e=>{manifestPromise=null;throw e});
  return manifestPromise;
 }
 async function load(subject){
  if(!SUBJECTS.includes(subject))throw Error("Unsupported neural model.");
  if(!cache.has(subject))cache.set(subject,(async()=>{const m=await catalog(),r=m.models.find(x=>x.subject===subject);const resp=await fetch(new URL(r.weight_file,base),{credentials:"same-origin",cache:"force-cache"});if(!resp.ok)throw Error("Vision Mini weights are missing. Upload "+r.weight_file+".");return {record:r,tensors:await decode(await resp.arrayBuffer(),r)}})().catch(e=>{cache.delete(subject);throw e}));
  return cache.get(subject);
 }
 function dense(input,w,b,out,relu){
  const y=new Float32Array(b);
  for(let i=0;i<input.length;i++){const value=input[i],start=i*out;for(let j=0;j<out;j++)y[j]+=value*w[start+j]}
  if(relu)for(let j=0;j<out;j++)y[j]=Math.max(0,y[j]);
  return y;
 }
 function infer(tensors,time,seed){
  if(!Array.isArray(tensors)||tensors.length!==8)throw Error("Model not loaded.");
  let x=features(time,seed);for(let l=0;l<3;l++)x=dense(x,tensors[2*l],tensors[2*l+1],DIMS[l+1],l!==2);
  const rgb=dense(x,tensors[7],tensors[6],PIXELS,false);
  const out=new Uint8ClampedArray(W*H*4);
  for(let j=0;j<W*H;j++){for(let k=0;k<3;k++)out[j*4+k]=Math.round(Math.min(1,Math.max(0,rgb[j*3+k]))*255);out[j*4+3]=255}
  return out;
 }
 async function generate(prompt,seed){
  const spec=parse(prompt);if(!spec)throw Error("Vision Mini supports a tree, forest, mountains or sunset, optionally at day, dusk or night. It is not a general photorealistic text-to-image model.");
  if(seed===undefined||seed===null)seed=root.crypto.getRandomValues(new Uint32Array(1))[0];
  const model=await load(spec.subject),rgba=infer(model.tensors,spec.time,seed);
  const cv=document.createElement("canvas");cv.width=W;cv.height=H;const ctx=cv.getContext("2d");if(!ctx)throw Error("Canvas unavailable.");
  const pixels=ctx.createImageData(W,H);pixels.data.set(rgba);ctx.putImageData(pixels,0,0);
  const up=document.createElement("canvas");up.width=W*8;up.height=H*8;const draw=up.getContext("2d");if(!draw)throw Error("Canvas unavailable.");draw.imageSmoothingEnabled=true;draw.imageSmoothingQuality="high";draw.drawImage(cv,0,0,up.width,up.height);
  return {png:up.toDataURL("image/png"),seed,model:model.record.id,nativeWidth:W,nativeHeight:H,width:up.width,height:up.height,spec};
 }
 root.AidenVisionMini={parse,request,features,validateManifest,decode,infer,catalog,load,generate};
 if(typeof module!=="undefined")module.exports=root.AidenVisionMini;
})(globalThis);
