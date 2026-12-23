const assert=require("assert"),vm=require("vm"),fs=require("fs");
const source=f=>fs.readFileSync("static/"+f,"utf8");
function element(tag){return {tagName:tag,children:[],append(...n){this.children.push(...n)},textContent:""}}
const x={document:{getElementById:()=>null,createElement:element},localStorage:{getItem:()=>null},confirm:()=>true};
vm.createContext(x);
vm.runInContext(source("browser_workspace.js"),x);
vm.runInContext(source("browser_code.js"),x);
const c=x.AidenBrowserCode,w=x.AidenBrowserWorkspace;
(async()=>{
 const hello="write me a simple html hello world site and display here";
 assert.equal(c.language(hello,w.route(hello)),null);
 const q="Write a Python program that adds two numbers";
 assert.equal(c.language(q,w.route(q)),"python");
 assert.equal(c.language("Create an interactive website calculator",w.route("Create an interactive website calculator")),"html");
 assert.equal(c.language("How does Python work?",null),null);
 assert.equal(c.language("Write a story about Python",null),null);
 assert.match((await c.route(q,null,{ready:()=>false})).answer,/Load Browser AI/);
 let calls=0;
 const reply={ready:()=>true,generateCode:async(question,language)=>{calls++;assert.equal(question,q);assert.equal(language,"python");return {answer:"```python\nprint(1+2)\n```",finish:"stop"}}};
 const r=await c.route(q,null,reply);assert.equal(calls,1);assert.equal(r.artifacts[0].code,"print(1+2)");assert.match(r.answer,/no execution/);
 const unsafe="<script>alert(1)</script>";
 const b=element("div");c.attach(b,{kind:"browser_code",language:"html",code:unsafe});
 assert.equal(b.children[0].children[1].textContent,unsafe);
 assert.equal(b.children[0].children[1].tagName,"pre");
 assert.match(b.children[0].children[0].children[2].href,/^data:text\/plain/);
 assert(!c.extract("```python\nprint(1)"));
 assert(!c.extract("```python\nprint(1)\n```\n```python\nprint(2)\n```"));
 const incomplete=await c.route(q,null,{ready:()=>true,generateCode:async()=>({answer:"```python\nprint(1)\n```",finish:"length"})});
 assert(incomplete.artifacts[0].incomplete);
 const j=await c.route("Generate a JSON file",null,{ready:()=>true,generateCode:async()=>({answer:"```json\n{}\n```",finish:"stop"})});
 assert.match(j.answer,/JSON syntax parses/);
 // Larger option is catalog-gated; code request is a separate bounded completion.
 for(const supported of [true,false]){
  const messages=[],model="Qwen2.5-1.5B-Instruct-q4f16_1-MLC",self={postMessage:m=>messages.push(m)};
  let requested=0;
  const SDK={prebuiltAppConfig:{model_list:supported?[{model_id:model}]:[]},CreateMLCEngine:async(m,config,opts)=>{requested++;assert.equal(m,model);assert.equal(opts.context_window_size,2048);return {chat:{completions:{create:async req=>{if(req.max_tokens!==12){assert.equal(req.max_tokens,768);assert.equal(req.messages.length,2)}return {choices:[{message:{content:"```python\nprint(1)\n```"},finish_reason:"stop"}]}}}}}}};
  vm.runInNewContext(source("browser_engine_worker.js").replace("await import(SDK)","await mockImport()"),{self,navigator:{gpu:{requestAdapter:async()=>({features:new Set(["shader-f16"])})}},mockImport:async()=>SDK});
  await self.onmessage({data:{id:1,type:"load",tier:"balanced"}});
  assert.equal(messages.at(-1).type,supported?"ready":"error");assert.equal(requested,supported?1:0);
  if(supported){await self.onmessage({data:{id:2,type:"code",question:q,language:"python"}});assert.equal(messages.at(-1).type,"code");assert.equal(messages.at(-1).finish,"stop");}
 }
 console.log("PASS: code routing, draft-only artifacts, missing model, truncation, JSON syntax, catalog-gated larger model, separate code completion.");
})().catch(e=>{console.error(e);process.exitCode=1});
