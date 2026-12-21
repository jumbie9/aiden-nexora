const assert=require('assert'),vm=require('vm'),fs=require('fs');
const nodes={};
const node=()=>({children:[],textContent:'',disabled:false,append(x){this.children.push(x)},replaceChildren(){this.children=[]}});
const state={enabled:true,configured:true,online:true,background_configured:true,running:false,counts:{learned:3,queued:4},interval_seconds:900,last:{},recent:[],directed_study:{total:1,evidence_records:2,targets:[{title:'Photosynthesis',state:'indexed',sources:2,phase:'refresh',next_due:Date.now()/1000+86400}]}};
const calls=[];const sandbox={$:id=>nodes[id]||(nodes[id]=node()),document:{createElement:node,hidden:false},api:async(name,b)=>{calls.push([name,b]);return state},notice:e=>{throw Error(e)},setInterval:()=>{}};
vm.createContext(sandbox);vm.runInContext(fs.readFileSync('static/discovery_ui.js','utf8'),sandbox);
(async()=>{
 await sandbox.discoveryRefresh();
 assert(nodes.studySummary.textContent.includes('1 requested subjects'));
 assert(nodes.studyTargets.children[0].textContent.includes('Photosynthesis · indexed · 2 source records'));
 assert(nodes.studyTargets.children[0].textContent.includes('next: refresh'));
 state.directed_study={total:0,evidence_records:0,targets:[]};await sandbox.discoveryRefresh();
 assert(nodes.studySummary.textContent.includes('ask Aiden'));assert.equal(nodes.studyTargets.children.length,0);
 assert(!nodes.discoveryRun.disabled);
 console.log('PASS: requested public study status, next phase, due date and empty state (simulated DOM).');
})().catch(e=>{console.error(e);process.exit(1)});
