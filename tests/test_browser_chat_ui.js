const assert=require("assert"),vm=require("vm"),fs=require("fs"),path=require("path");
const source=file=>fs.readFileSync(path.join(__dirname,"../static",file),"utf8");
async function testWorker(failProbe=false){
 const emitted=[];const self={postMessage:data=>emitted.push(data)};
 const webllm={CreateMLCEngine:async(model,config,opts)=>{
  assert.equal(model,"Qwen2.5-0.5B-Instruct-q4f16_1-MLC");assert.equal(opts.context_window_size,1024);
  config.initProgressCallback({text:"loading"});
  return {chat:{completions:{create:async req=>{
   assert.equal(req.model,model);
   if(failProbe||req.messages.at(-1).content==="fail")throw Error("Model not loaded");
   return {choices:[{message:{content:"Genuine mock reply"}}]};
  }}}};
 }};
 vm.runInNewContext(source("browser_engine_worker.js").replace("await import(SDK)","await mockImport()"),{self,navigator:{gpu:{requestAdapter:async()=>({features:new Set(["shader-f16"])})}},mockImport:async()=>webllm});
 await self.onmessage({data:{id:1,type:"load"}});
 assert.equal(emitted.at(-1).type,failProbe?"error":"ready");
 await self.onmessage({data:{id:2,type:"chat",question:"hello"}});
 assert.equal(emitted.at(-1).type,failProbe?"error":"answer");
 if(!failProbe){await self.onmessage({data:{id:3,type:"chat",question:"fail"}});assert.equal(emitted.at(-1).type,"error");}
}
async function testUI(){
 const ids=["browserModelLoad","browserModelServer","browserModelStatus","browserModelRemember","provider"];
 const els=Object.fromEntries(ids.map(id=>[id,{textContent:"",checked:false,disabled:false,hidden:false}]));
 let worker,apiCalls=0,failChat=false,failLoad=false;
 class Worker{
  constructor(){worker=this;this.terminated=false}
  postMessage(req){queueMicrotask(()=>{if(req.type==="load")this.onmessage({data:failLoad?{id:req.id,type:"error",message:"blocked"}:{id:req.id,type:"ready",model:"Qwen2.5-0.5B-Instruct-q4f32_1-MLC"}});else this.onmessage({data:failChat?{id:req.id,type:"error",message:"model missing"}:{id:req.id,type:"answer",answer:"Hi!",model:"Qwen2.5-0.5B-Instruct-q4f32_1-MLC"}})})}
  terminate(){this.terminated=true}
 }
 const window={Worker,isSecureContext:true};
 vm.runInNewContext(source("browser_chat.js"),{window,Worker,document:{getElementById:id=>els[id]},confirm:()=>true,notice:()=>{},refresh:()=>{},busy:false,api:async(path,body)=>{assert.equal(path,"browser-chat/record");assert.equal(body.answer,"Hi!");apiCalls++;return {chat_id:7}},setTimeout,clearTimeout});
 const a=window.AidenBrowserChat;
 assert(!a.active());
 await els.browserModelLoad.onclick();assert(a.active());assert(els.browserModelLoad.disabled);
 assert.equal((await a.reply("Hello")).answer,"Hi!");assert.equal(apiCalls,0);
 els.browserModelRemember.checked=true;
 assert.equal((await a.reply("Hello")).chat_id,7);assert.equal(apiCalls,1);
 failChat=true;await assert.rejects(a.reply("Hello"),/No cloud fallback/);assert(a.active());assert(worker.terminated);assert(!els.browserModelLoad.disabled);
 els.browserModelServer.onclick();assert(!a.active());
 failLoad=true;await els.browserModelLoad.onclick();assert(a.active());await assert.rejects(a.reply("Hello"),/not ready/);assert.equal(apiCalls,1);
}
(async()=>{await testWorker();await testWorker(true);await testUI();console.log("Browser worker and chat UI mocked tests passed");})().catch(e=>{console.error(e);process.exitCode=1});
