const assert=require("assert"),fs=require("fs"),path=require("path"),vm=require("vm");
(async()=>{
 const ids=["independentStatus","independentCheck","independentModels","settingsOpen"];
 const el=Object.fromEntries(ids.map(id=>[id,{textContent:"",disabled:false,addEventListener(name,fn){assert.equal(name,"click");this.refresh=fn}}]));
 const calls=[];
 vm.runInNewContext(fs.readFileSync(path.join(__dirname,"../static/independent_ui.js"),"utf8"),{
  $:id=>el[id],api:async(name,body)=>{calls.push(name);if(name==="independent/status")return {policy:"independent",chat_provider:"browser",image_provider:"none",engine_configured:false,storage:"ephemeral",model:"aiden-local",image_model:"turbo",external_ai_enabled:false};assert.equal(name,"independent/test");assert.equal(Object.keys(body).length,0);return {reachable:true,models:["aiden-local"],selected_available:true,message:"Model catalog retrieved"}}
 });
 await el.settingsOpen.refresh();assert(el.independentStatus.textContent.includes("browser"));assert(el.independentModels.textContent.includes("External AI providers blocked."));
 await el.independentCheck.onclick();assert(el.independentModels.textContent.includes("Model catalog retrieved"));assert(el.independentModels.textContent.includes("aiden-local"));assert(!el.independentCheck.disabled);assert.deepEqual(calls,["independent/status","independent/test"]);
 console.log("PASS: independent policy status and manual model catalog test; no automatic generation (simulated DOM).");
})().catch(e=>{console.error(e);process.exitCode=1});
