const assert=require('assert'),vm=require('vm'),fs=require('fs');
const nodes={};const id='a'.repeat(32);
const node=()=>({children:[],textContent:'',value:'',disabled:false,hidden:false,replaceChildren(...xs){this.children=xs;if(xs.length&&!this.value)this.value=xs[0].value},append(...xs){this.children.push(...xs)}});
let selected={id,name:'typing.py',kind:'self_patch',syntax:'passed',body:'print(1)',diff:'+print(1)',detail:'compiled',approved:0,sha:'b'.repeat(64),target:'nexora/typing.py',run_status:'',output:''};
const calls=[];const sandbox={$:x=>nodes[x]||(nodes[x]=node()),document:{createElement:node,hidden:false},notice:e=>{throw Error(e)},setInterval:()=>{},confirm:()=>true,
 api:async(path,body)=>{calls.push([path,body]);if(path==='code-lab')return {files:[selected],targets:['nexora/typing.py'],execution:'Safe Python (bounded subset)',docker_enabled:false};if(path==='code-lab/file/'+id)return selected;if(path==='code-lab/approve'){selected={...selected,approved:1};return selected}throw Error(path)}};
vm.createContext(sandbox);vm.runInContext(fs.readFileSync('static/code_lab_ui.js','utf8'),sandbox);
(async()=>{
 await sandbox.labRefresh();assert(nodes.labStatus.textContent.includes('Safe Python'));
 await nodes.labOpen.onclick();assert.equal(nodes.labEditor.value,'print(1)');assert.equal(nodes.labDiff.textContent,'+print(1)');
 assert(nodes.labDownload.hidden);assert(nodes.labRun.disabled);assert(nodes.labDockerOption.disabled);assert(!nodes.labApprove.disabled);
 await nodes.labApprove.onclick();assert(calls.some(x=>x[0]==='code-lab/approve'&&x[1].sha==='b'.repeat(64)));
 assert(!nodes.labDownload.hidden);assert.equal(nodes.labDownload.href,'/api/code-lab/download/'+id);
 assert(nodes.labApprove.disabled);
 nodes.labFiles.onchange();assert(nodes.labDownload.hidden);assert(nodes.labRun.disabled);
 console.log('PASS: Programming Lab source display, exact-revision approval, download gating, Docker disabled in cloud (simulated DOM).');
})().catch(e=>{console.error(e);process.exit(1)});
