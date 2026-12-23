const assert=require("assert"),vm=require("vm"),fs=require("fs"),crypto=require("crypto");
const src=fs.readFileSync("static/browser_workspace.js","utf8");
const data=new Map();
const ls={getItem:k=>data.get(k)||null,setItem:(k,v)=>data.set(k,v)};
function element(tag){return {tagName:tag,children:[],attrs:{},textContent:"",append(...n){this.children.push(...n)},setAttribute(k,v){this.attrs[k]=v}}}
const els={browserWorkspaceStatus:element("small"),browserDeviceMemory:element("input"),browserMemoryClear:element("button")};
let clicks=true;
function load(){const sandbox={localStorage:ls,document:{getElementById:id=>els[id],createElement:element},confirm:()=>clicks,navigator:{clipboard:{writeText:async()=>{}}}};vm.createContext(sandbox);vm.runInContext(src,sandbox);return sandbox.AidenBrowserWorkspace;}
let a=load();
assert.match(a.route("Remember my name is Rohan").answer,/memory is off/);
clicks=false;els.browserDeviceMemory.checked=true;els.browserDeviceMemory.onchange();assert(!a.read().enabled);
clicks=true;els.browserDeviceMemory.checked=true;els.browserDeviceMemory.onchange();assert(a.read().enabled);
assert.match(a.route("Remember my name is Rohan").answer,/Saved to memory/);
assert.match(a.route("Remember my favorite language is Python").answer,/Saved/);
assert.match(a.route("Remember my password is secret123").answer,/will not save/);
assert.equal(a.read().notes.length,2);
a=load();assert.match(a.route("What is my name?").answer,/Rohan/);assert.match(a.context("Tell me about Python"),/favorite language is Python/);assert.equal(a.context("Tell me about mountains"),"");
assert.match(a.route("My name is Sam.").answer,/Saved/);assert.match(a.route("What is my name?").answer,/Sam/);assert.equal(a.read().notes.length,2);
assert.match(a.route("forget my name").answer,/Removed 1/);assert.match(a.route("what is my name?").answer,/don't have/);
assert.match(a.route("show my saved memories").answer,/Python/);
assert(!a.setEnabled(false)||!a.read().enabled);assert.equal(a.context("Python"),"");
a.setEnabled(true);clicks=false;els.browserMemoryClear.onclick();assert.equal(a.read().notes.length,1);clicks=true;els.browserMemoryClear.onclick();assert.equal(a.read().notes.length,0);
for(const q of ["write a simple html hello world website and display it here","write me a simple html hello world site and display here"]){
 const r=a.route(q);assert.equal(r.mode,"browser_tool");assert.equal(r.artifacts[0].spec.kind,"hello");const h=a.html(r.artifacts[0].spec);assert.match(h,/<h1>Hello World!<\/h1>/);
 const css=h.match(/<style>(.*?)<\/style>/s)[1];const hash="sha256-"+crypto.createHash("sha256").update(css).digest("base64");assert(h.includes(hash));assert(fs.readFileSync("main.py","utf8").includes(hash));assert(!/<script[ >]/i.test(h));
}
const r=a.route("build a portfolio website for Rohan");assert.equal(r.artifacts[0].spec.kind,"portfolio");assert.match(a.html(r.artifacts[0].spec),/Selected work/);
const evil=a.route("build a website called <script>alert(1)</script>");const h=a.html(evil.artifacts[0].spec);assert(!h.includes("<script>"));assert(h.includes("&lt;script&gt;"));
assert.equal(a.route("create a login website").artifacts,undefined);assert.equal(a.route("How do I create a website?"),null);
const bubble=element("div");a.attach(bubble,r.artifacts[0]);const frame=bubble.children[0].children[1];assert.equal(frame.tagName,"iframe");assert.equal(frame.attrs.sandbox,"");assert(frame.srcdoc.includes("<title>Rohan</title>"));assert(frame.srcdoc.includes("default-src 'none'"));
console.log("PASS: opt-in persistent device notes, secret exclusion, recall/forget/clear, context matching, local HTML composition, escaped content and sandboxed source preview.");
