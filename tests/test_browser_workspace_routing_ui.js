const assert=require("assert"),vm=require("vm"),fs=require("fs");
const code=fs.readFileSync("static/app.js","utf8");
const source=code.slice(code.indexOf("async function send("),code.indexOf("async function refresh("));
const map=new Map(),els=new Map(),bubbles=[];
function $(id){if(!els.has(id))els.set(id,{value:"",disabled:false,textContent:"",focus(){}});return els.get(id)}
let chat=0,calls=0,active=false,codeCalls=0;
const sandbox={$,busy:false,state:{provider:"browser",image_backend:{provider:"none",available:false}},stopVoice(){},canSpeak:()=>false,bubble(...x){bubbles.push(x)},spokenReply(...x){bubbles.push(x)},setInterval,clearInterval,confirm:()=>true,localStorage:{getItem:k=>map.get(k),setItem:(k,v)=>map.set(k,v)},
 AidenBrowserChat:{active:()=>active,ready:()=>active,generateCode:async()=>{codeCalls++;return {answer:"```python\nprint(3)\n```",finish:"stop"}},reply:async()=>{chat++;return {answer:"model"}}},api:async()=>{calls++;return {answer:"server"}}};
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync("static/browser_workspace.js","utf8"),sandbox);
vm.runInContext(fs.readFileSync("static/browser_images.js","utf8"),sandbox);
vm.runInContext(fs.readFileSync("static/browser_code.js","utf8"),sandbox);
vm.runInContext(source,sandbox);
(async()=>{
 $("question").value="Write a simple HTML Hello World website and display it here";await sandbox.send();
 const reply=bubbles.at(-1);assert.match(reply[0],/local Hello World website/);assert.equal(reply[9][0].kind,"browser_website");assert.equal(chat,0);assert.equal(calls,0);
 sandbox.AidenBrowserWorkspace.setEnabled(true);$("question").value="Remember my name is Rohan";await sandbox.send();assert.match(bubbles.at(-1)[0],/Saved to memory/);
 $("question").value="What is my name?";await sandbox.send();assert.match(bubbles.at(-1)[0],/Rohan/);assert.equal(chat,0);assert.equal(calls,0);
 const old=sandbox.AidenBrowserWorkspace;sandbox.AidenBrowserWorkspace=undefined;$("question").value="Create a website for a bakery";await sandbox.send();assert.match(bubbles.at(-1)[0],/tools did not load/);assert.equal(chat,0);sandbox.AidenBrowserWorkspace=old;
 active=true;$("question").value="How do computers work?";await sandbox.send();assert.equal(chat,1);assert.equal(calls,0);
 $("question").value="Write a Python program that adds two numbers";await sandbox.send();assert.equal(codeCalls,1);assert.equal(chat,1);assert.equal(calls,0);assert.equal(bubbles.at(-1)[9][0].kind,"browser_code");
 sandbox.AidenVisionMini={request:q=>q.startsWith("Generate a neural image")?"tree at dusk":null,generate:async p=>({png:"data:image/png;base64,TEST",seed:42})};
 $("question").value="Generate a neural image of a tree at dusk";await sandbox.send();assert.match(bubbles.at(-1)[0],/Vision Mini neural illustration/);assert.equal(bubbles.at(-1)[3],"data:image/png;base64,TEST");assert.equal(bubbles.at(-1)[8],"browser_neural_image");assert.equal(calls,0);
 active=false;sandbox.state.provider="openrouter";$("question").value="Create a website for a bakery";await sandbox.send();assert.equal(calls,1);
 console.log("PASS: no-model website and memory routing under browser provider, ordinary browser replies, server mode unchanged.");
})().catch(e=>{console.error(e);process.exitCode=1});
