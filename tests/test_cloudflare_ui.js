const assert=require('assert'),vm=require('vm'),fs=require('fs');
const code=fs.readFileSync('static/app.js','utf8');
const source=code.slice(code.indexOf('async function send('),code.indexOf('async function refresh('));
let calls=[],bubbles=[],allow=true,provider='cloudflare';
const elements=new Map();
function $(id){if(!elements.has(id))elements.set(id,{value:'',disabled:false,textContent:'',focus(){}});return elements.get(id)}
const sandbox={$,busy:false,state:{provider:'openrouter'},stopVoice(){},canSpeak:()=>false,confirm:()=>allow,bubble(...x){bubbles.push(x)},spokenReply(...x){bubbles.push(x)},setInterval,clearInterval,
api:async(path,data)=>{calls.push([path,data]);if(path==='chat'||path==='image/prepare')return {mode:'image_request',answer:provider==='none'?'Unavailable':'Ready',image_prompt:'a tree',image_backend:{provider,available:provider!=='none'}};if(path==='image')return {id:'test'};throw Error(path)},
waitImageJob:async()=>({url:'/api/images/tree.png'})};
vm.createContext(sandbox);vm.runInContext(source,sandbox);
(async()=>{
 $('question').value='can you generate an image of a tre';await sandbox.send();
 assert.deepEqual(calls.map(c=>c[0]),['chat','image']);assert.equal(calls[1][1].question,'a tree');assert.equal(calls[1][1].confirm_cloud,true);assert.equal(bubbles.at(-1)[3],'/api/images/tree.png');
 calls=[];allow=false;$('question').value='can you generate an image of a tre';await sandbox.send();assert.deepEqual(calls.map(c=>c[0]),['chat']);assert.equal($('question').value,'can you generate an image of a tre');
 calls=[];provider='none';$('question').value='generate an image of a tree';await sandbox.send();assert.deepEqual(calls.map(c=>c[0]),['chat']);assert.equal(bubbles.at(-1)[0],'Unavailable');
 calls=[];provider='local';$('question').value='a tree';await sandbox.send(true);assert.deepEqual(calls.map(c=>c[0]),['image/prepare','image']);assert.equal(calls[1][1].confirm_cloud,false);
 console.log('PASS: Cloudflare chat image routing, single job, inline image, cloud cancellation, missing provider, local image button.');
})().catch(e=>{console.error(e);process.exitCode=1});
