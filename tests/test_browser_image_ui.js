const assert=require('assert'),vm=require('vm'),fs=require('fs');
const code=fs.readFileSync('static/app.js','utf8');
const source=code.slice(code.indexOf('async function send('),code.indexOf('async function refresh('));
let calls=[],bubbles=[],allow=true,chat=0,draws=0;
const elements=new Map();
function $(id){if(!elements.has(id))elements.set(id,{value:'',disabled:false,textContent:'',focus(){}});return elements.get(id)}
const sandbox={$,busy:false,state:{image_backend:{available:false,provider:'none'}},stopVoice(){},canSpeak:()=>false,confirm:()=>allow,bubble(...x){bubbles.push(x)},spokenReply(...x){bubbles.push(x)},setInterval,clearInterval,
 AidenBrowserChat:{active:()=>true,reply:async q=>{chat++;return {answer:'text'}}},
 api:async(path,data)=>{calls.push([path,data]);assert.equal(path,'browser-image');return {id:'job'}},
 waitImageJob:async()=>({url:'/api/images/tree.png'})};
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync('static/browser_images.js','utf8'),sandbox);
const a=sandbox.AidenBrowserImages;
assert.equal(a.extract('generate an image of a tree'),'a tree');
assert.equal(a.extract('can you genrate an imge of a tre'),'a tree');
assert.equal(a.extract('How do image generators work?'),null);
assert.equal(a.extract('draw a conclusion'),null);
assert.equal(a.extract('generate a photo of a tree'),'photo of a tree');
assert(a.scene('a tree'));assert(!a.scene('a photorealistic tree'));assert(!a.scene('a tree with a bird'));
a.render=()=>{draws++;return 'data:image/png;base64,AAAA'};
vm.runInContext(source,sandbox);
(async()=>{
 $('question').value='generate an image of a tree';await sandbox.send();
 assert.equal(draws,1);assert.equal(chat,0);assert.equal(calls.length,0);assert.equal(bubbles.at(-1)[3],'data:image/png;base64,AAAA');
 $('question').value='a forest';await sandbox.send(true);assert.equal(draws,2);
 $('question').value='generate a photo of a tree';await sandbox.send();assert.equal(draws,2);assert.equal(chat,0);assert.equal(calls.length,0);assert.match(bubbles.at(-1)[0],/cannot create that image/);
 $('question').value='How do trees grow?';await sandbox.send();assert.equal(chat,1);
 sandbox.state.image_backend={available:true,provider:'independent',model:'turbo'};
 $('question').value='generate a photo of a tree';await sandbox.send();assert.deepEqual(calls.map(x=>x[0]),['browser-image']);assert.equal(calls[0][1].provider,'independent');assert.equal(calls[0][1].confirmed,true);assert.equal(bubbles.at(-1)[3],'/api/images/tree.png');
 allow=false;$('question').value='generate an image of a tree';await sandbox.send();assert.equal(calls.length,1);assert.match(bubbles.at(-1)[0],/cancelled/);
 allow=true;sandbox.state.image_backend={available:true,provider:'cloudflare'};$('question').value='generate an image of a tree';await sandbox.send();assert.equal(draws,3);assert.equal(calls.length,1);
 const old=sandbox.AidenBrowserImages;sandbox.AidenBrowserImages=undefined;
 $('question').value='generate an image of a tree';await sandbox.send();
 assert.match(bubbles.at(-1)[0],/Local image tool did not load/);assert.equal(chat,1);assert.equal(calls.length,1);
 sandbox.AidenBrowserImages=old;
 console.log('PASS: browser image intent, offline illustration, no text call, unsupported photo, independent confirmation, no cloud fallback.');
})().catch(e=>{console.error(e);process.exitCode=1});
