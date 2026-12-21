const assert=require('assert'), vm=require('vm'),fs=require('fs');
const nodes={};
function node(){return {textContent:'',children:[],className:'',append(x){this.children.push(x)},replaceChildren(){this.children=[]}}}
const data={enabled:true,interval_seconds:60,focus:null,trials:0,recent_predictions:[],recent_events:[],
 self_model:{enabled:true,observation:{at:'now',provider:'openrouter',indexed:1,catalog:100,passed:2,assessed:3},
 goal:{title:'Measure competency',plan:'Complete one check.',baseline:3,target:4},
 history:[{at:'now',title:'Study',outcome:'progress observed',baseline:0,observed:1,reason:'Measured only'}]}};
let requests=[];
const sandbox={$:id=>nodes[id]||(nodes[id]=node()),document:{createElement:node},
 api:async(name,body)=>{requests.push([name,body]);return data},notice:e=>{throw Error(e)}};
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync('static/cognition.js','utf8'),sandbox);
(async()=>{
 await sandbox.cognitiveRefresh();
 assert(nodes.metaState.textContent.includes('2/3'));
 assert(nodes.metaGoal.textContent.includes('target 4'));
 assert(nodes.metaReviews.children[0].textContent.includes('progress observed'));
 await nodes.cognitiveToggle.onclick();
 assert.equal(requests.find(r=>r[0]==='cognition/configure')[1].enabled,false);
 data.enabled=false;data.self_model.enabled=false;
 await sandbox.cognitiveRefresh();
 assert(nodes.metaState.textContent.startsWith('Paused'));
 assert(nodes.metaGoal.textContent.startsWith('Paused'));
 console.log('PASS: self-model observations, goal target, reflection history, workspace pause control (simulated DOM).');
})().catch(e=>{console.error(e);process.exit(1)});
