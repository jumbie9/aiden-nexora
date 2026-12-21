const vm=require('vm'),fs=require('fs'),assert=require('assert');
let focus=null,fetches=[],copied=[],shared=[];
class Node{
 constructor(tag){this.tag=tag;this.children=[];this.attrs={};this.events={};this.open=false;this.hidden=false;this.disabled=false;this.textContent='';this.className='';this.classes=new Set();this.classList={toggle:c=>this.classes.has(c)?(this.classes.delete(c),false):(this.classes.add(c),true),remove:c=>this.classes.delete(c)}}
 append(...nodes){this.children.push(...nodes)}
 setAttribute(k,v){this.attrs[k]=v}
 getAttribute(k){return k==='src'?this.src:this.attrs[k]}
 removeAttribute(k){delete this[k]}
 addEventListener(e,fn){this.events[e]=fn}
 focus(){focus=this}
 click(){if(!this.disabled)this.events.click?.({target:this})}
 showModal(){this.open=true}
 close(){this.open=false;this.events.close?.()}
}
function lookup(n,fn){if(fn(n))return n;for(const c of n.children){const x=lookup(c,fn);if(x)return x}}
const body=new Node('body');
const png=new Blob(['PNG-fixture'],{type:'image/png'});
const navigator={clipboard:{write:async a=>copied.push(a)},share:async a=>shared.push(a),canShare:()=>true};
class FileMock extends Blob{constructor(parts,name,o){super(parts,o);this.name=name}}
const sandbox={document:{body,createElement:t=>new Node(t)},location:{origin:'https://aiden.example'},URL,AbortController,navigator,ClipboardItem:class{constructor(data){this.data=data}},File:FileMock,fetch:async(path,o)=>{fetches.push([path,o]);return {ok:true,blob:async()=>png}},window:{}};
sandbox.window.ClipboardItem=sandbox.ClipboardItem;sandbox.window.File=FileMock;
vm.createContext(sandbox);vm.runInContext(fs.readFileSync('static/image_viewer.js','utf8'),sandbox);
(async()=>{
 const viewer=sandbox.window.AidenImages,path='/api/images/'+'a'.repeat(32)+'.png';
 const image=new Node('img');image.src=path;image.alt='Tree';const frame=viewer.attach(image,true);body.append(frame);
 const trigger=lookup(frame,n=>n.className==='aiden-image-trigger');assert(trigger);assert.equal(trigger.children[0],image);
 const inline=lookup(frame,n=>n.textContent==='Download PNG');assert.equal(inline.href,path+'?download=1');
 trigger.click();const dialog=lookup(body,n=>n.tag==='dialog');assert(dialog.open);
 const full=lookup(dialog,n=>n.className==='image-view-full');assert.equal(full.src,path);full.naturalWidth=1800;full.naturalHeight=1200;full.onload();
 assert(lookup(dialog,n=>n.textContent==='1800 × 1200 pixels · PNG'));
 const download=lookup(dialog,n=>n.textContent==='Download PNG');assert.equal(download.href,path+'?download=1');assert.equal(download.download,'Aiden-'+'a'.repeat(32)+'.png');
 const zoom=lookup(dialog,n=>n.textContent==='Actual size');zoom.click();assert.equal(zoom.textContent,'Fit to window');zoom.click();assert.equal(zoom.textContent,'Actual size');
 await new Promise(r=>setImmediate(r));
 assert.equal(fetches[0][0],path);assert.equal(fetches[0][1].credentials,'same-origin');
 const copy=lookup(dialog,n=>n.textContent==='Copy image');assert(!copy.disabled);copy.click();
 const share=lookup(dialog,n=>n.textContent==='Share image');assert(!share.hidden);share.click();
 await new Promise(r=>setImmediate(r));assert.equal(copied.length,1);assert.equal(shared.length,1);assert.equal(shared[0].files[0].name,download.download);
 dialog.close();assert.equal(focus,trigger);assert.equal(full.src,undefined);
 viewer.show('https://evil.example'+path);assert(!dialog.open);viewer.show(path+'?test=1');assert(!dialog.open);
 console.log('PASS: image trigger, authenticated download links, fit/actual toggle, copy/share original file, close/focus restore, external URL rejection (simulated DOM).')
})().catch(e=>{console.error(e);process.exitCode=1});
