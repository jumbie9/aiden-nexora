const assert=require('assert'),vm=require('vm'),fs=require('fs');
const nodes={};
const node=()=>({textContent:'',children:[],disabled:false,hidden:false,append(x){this.children.push(x)},replaceChildren(){this.children=[]}});
const state={enabled:true,running:true,configured:true,online:true,background_configured:true,interval_seconds:300,batch_size:8,parallel_fetches:2,cooldown_seconds:0,
 requested_targets:[{name:'Guyanese Creole English',state:'queued'}],requested_count:1,
 counts:{human:{indexed:4,queued:7800,retry:0},computer:{indexed:4,queued:110,retry:0}},starter_samples:20,sample_passes:1,model_tests:false,
 active_batch:{targets:[{name:'Spanish'},{name:'JavaScript'},{name:'French'},{name:'Python'}],fetching:[{name:'Spanish'},{name:'JavaScript'}]},
 last_batch:{at:'now',status:'completed',attempted:8,selected:8,indexed:7,retry:1,results:[{name:'English'},{name:'Python'}]},
 assessment:{enabled:true,model:'mock',daily_used:1,daily_limit:6,passed:1,completed:1,cases:147,unavailable:0,tested_subjects:1,sample_complete_subjects:0,coverage:{}},
 training:{running:false,enabled:false,available:false,active:null,last:{}},recent:[],last:{}};
const calls=[];const sandbox={$:id=>nodes[id]||(nodes[id]=node()),document:{hidden:false,createElement:node},api:async(name,body)=>{calls.push([name,body]);return state},notice:e=>{throw Error(e)},setInterval:()=>{},confirm:()=>false};
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync('static/languages_ui.js','utf8'),sandbox);
(async()=>{
 await sandbox.languagesRefresh();
 assert(nodes.languageStatus.textContent.includes('8 targets per round'));
 assert(nodes.languageStatus.textContent.includes('2 concurrent reference fetches'));
 assert(nodes.languageActive.textContent.includes('Spanish, JavaScript, French, Python'));
 assert(nodes.languageActive.textContent.includes('Fetching now: Spanish, JavaScript'));
 assert(nodes.languageLast.textContent.includes('8/8 attempted'));
 assert(nodes.languageRun.disabled);
 assert(nodes.languageRequested.textContent.includes('Guyanese Creole English · queued'));
 state.running=false;state.active_batch={targets:[],fetching:[]};state.cooldown_seconds=120;
 await sandbox.languagesRefresh();
 assert(nodes.languageStatus.textContent.includes('cooldown: 2 min'));
 assert(nodes.languageRun.disabled);
 state.cooldown_seconds=0;await sandbox.languagesRefresh();
 assert(!nodes.languageRun.disabled);
 await nodes.languageRun.onclick();assert(calls.some(c=>c[0]==='languages/run'));
 console.log('PASS: batch size, concurrent targets, batch progress, cooldown, run control (simulated DOM).');
})().catch(e=>{console.error(e);process.exit(1)});
