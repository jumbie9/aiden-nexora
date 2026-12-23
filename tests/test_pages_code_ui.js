const fs=require("fs"),vm=require("vm"),assert=require("assert");
const els=new Map();
function element(tag){return {tagName:tag,children:[],value:"",textContent:"",getAttribute(k){return this[k]},append(...n){this.children.push(...n)},replaceChildren(){this.children=[]},focus(){}}}
let calls=0;
const x={document:{getElementById:id=>{if(!els.has(id))els.set(id,element(id));return els.get(id)},createElement:element,createTextNode:t=>({textContent:t}),querySelector:()=>null,querySelectorAll:()=>[]},localStorage:{getItem:()=>null},setTimeout,clearTimeout,confirm:()=>true};
x.window=x;x.AidenBrowserChat={ready:()=>true,label:()=>"browser · Qwen 0.5B",generateCode:async(q,lang)=>{calls++;assert.equal(lang,"python");return {answer:"```python\nprint(3)\n```",finish:"stop"}}};
vm.createContext(x);
for(const f of ["static/browser_workspace.js","static/browser_images.js","static/browser_code.js","pages_source/page.js"])vm.runInContext(fs.readFileSync(f,"utf8"),x);
(async()=>{
 els.get("question").value="Write a Python program that adds two numbers";
 await x.send();
 const response=els.get("messages").children.at(-1);
 assert.equal(calls,1);
 assert.equal(response.children.at(-1).children[1].tagName,"pre");
 assert.equal(response.children.at(-1).children[1].textContent,"print(3)");
 x.AidenVisionMini={request:q=>q.startsWith("Generate a neural image")?"tree at dusk":null,generate:async()=>({png:"data:image/png;base64,TEST",seed:17})};
 els.get("question").value="Generate a neural image of a tree at dusk";await x.send();
 const imageReply=els.get("messages").children.at(-1);assert.match(imageReply.children[1].textContent,/Vision Mini neural illustration/);assert.equal(imageReply.children.at(-1).children[0].src,"data:image/png;base64,TEST");
 console.log("PASS: standalone page routes natural-language source request into downloadable literal source artifact (simulated DOM and model).");
})().catch(e=>{console.error(e);process.exitCode=1});
