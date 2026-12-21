let labState=null,labSelected=null,labBusy=false;
const labOption=(value,label)=>{const o=document.createElement('option');o.value=value;o.textContent=label;return o};
function labControls(){
 const r=labSelected;
 $('labApprove').disabled=labBusy||!r||r.kind!=='self_patch'||r.syntax!=='passed'||!!r.approved;
 $('labRun').disabled=labBusy||!r||r.kind!=='program'||r.syntax!=='passed'||($('labMode').value==='docker'&&!labState?.docker_enabled);
 $('labAnalyze').disabled=labBusy||!r||r.kind!=='upload';
 $('labDownload').hidden=!r||(r.kind==='self_patch'&&!r.approved);
 if(!$('labDownload').hidden){$('labDownload').href='/api/code-lab/download/'+r.id;$('labDownload').download=r.name}
 for(const id of ['labGenerate','labSaveProgram','labPropose','labUpload','labOpen','labDelete','labReadSource','labRefresh'])$(id).disabled=labBusy;
}
function labShow(r){
 labSelected=r;$('labEditor').value=r.body||'';$('labDetail').textContent=r.name+' · '+r.detail+(r.kind==='self_patch'?' · Target '+r.target+' · '+(r.approved?'Approved for export':'Not approved'):'');
 $('labDiff').textContent=r.diff||'';$('labOutput').textContent=r.run_status?'Execution: '+r.run_status+'\n'+(r.output||''):'';
 $('labFiles').value=r.id;labControls()
}
async function labRefresh(){
 labState=await api('code-lab');$('labDockerOption').disabled=!labState.docker_enabled;if(!labState.docker_enabled)$('labMode').value='safe';$('labStatus').textContent=labState.files.length+' saved files · '+labState.execution;
 const selected=$('labFiles').value;const target=$('labTarget').value;
 $('labFiles').replaceChildren(...labState.files.map(r=>labOption(r.id,r.name+' · '+r.kind+' · '+r.syntax)));
 $('labTarget').replaceChildren(...labState.targets.map(t=>labOption(t,t)));
 if(labState.targets.includes(target))$('labTarget').value=target;
 if(labState.files.some(r=>r.id===selected))$('labFiles').value=selected;
 if(labSelected&&!labState.files.some(r=>r.id===labSelected.id)){labSelected=null;$('labEditor').value='';$('labDetail').textContent='';$('labDiff').textContent='';$('labOutput').textContent=''}
 labControls();
}
async function labAction(fn){
 if(labBusy)return;labBusy=true;labControls();
 try{await fn()}catch(e){notice(e.message||'Programming Lab operation failed.')}finally{labBusy=false;labControls()}
}
$('labRefresh').onclick=()=>labAction(labRefresh);
$('labGenerate').onclick=()=>labAction(async()=>{const r=await api('code-lab/generate',{goal:$('labGoal').value,name:$('labName').value},65000);await labRefresh();labShow(r)});
$('labSaveProgram').onclick=()=>labAction(async()=>{const r=await api('code-lab/save-program',{name:$('labName').value,body:$('labEditor').value});await labRefresh();labShow(r)});
$('labReadSource').onclick=()=>labAction(async()=>{const r=await api('code-lab/source?target='+encodeURIComponent($('labTarget').value));labSelected=null;$('labEditor').value=r.body;$('labDetail').textContent='Current source · '+r.target;$('labDiff').textContent='';$('labOutput').textContent='';labControls()});
$('labPropose').onclick=()=>{const target=$('labTarget').value;if(!confirm('Send the selected application module '+target+' and improvement goal to the selected AI model? This only creates a draft.'))return;return labAction(async()=>{const r=await api('code-lab/propose',{target,goal:$('labPatchGoal').value,share_confirmed:true},65000);await labRefresh();labShow(r)})};
$('labUpload').onclick=()=>labAction(async()=>{const f=$('labUploadInput').files[0];if(!f||f.size>65536)throw Error('Select a text file up to 64 KiB.');const r=await api('code-lab/upload',{name:f.name,body:await f.text()});await labRefresh();labShow(r)});
$('labOpen').onclick=()=>labAction(async()=>{const id=$('labFiles').value;if(!id)throw Error('Select a workspace file.');labShow(await api('code-lab/file/'+id))});
$('labDelete').onclick=()=>{const id=$('labFiles').value;if(!id||!confirm('Delete this workspace file?'))return;return labAction(async()=>{await api('code-lab/remove',{id});await labRefresh()})};
$('labApprove').onclick=()=>{const r=labSelected;if(!r||!confirm('Approve this exact saved revision for export? Review and test the replacement before committing it.'))return;return labAction(async()=>{const x=await api('code-lab/approve',{id:r.id,sha:r.sha});await labRefresh();labShow(x)})};
$('labRun').onclick=()=>{const r=labSelected;const mode=$('labMode').value==='docker'?'docker':'safe';if(!r||!confirm('Run the exact saved program '+r.name+' using '+(mode==='docker'?'isolated local Docker':'Safe Python')+'? Editor changes are not included until saved.'))return;return labAction(async()=>{const x=await api('code-lab/run',{id:r.id,confirmed:true,mode},60000);await labRefresh();labShow(x)})};
$('labAnalyze').onclick=()=>{const r=labSelected;if(!r||!confirm('Send the content of '+r.name+' and your question to the selected AI model? The model provider may retain submitted content.'))return;return labAction(async()=>{const x=await api('code-lab/analyze',{id:r.id,question:$('labAnalysisQuestion').value,share_confirmed:true},65000);$('labOutput').textContent=x.answer})};
$('labMode').onchange=labControls;
$('labFiles').onchange=()=>{labSelected=null;$('labEditor').value='';$('labDetail').textContent='Open the selected file to inspect it.';$('labDiff').textContent='';$('labOutput').textContent='';labControls()};
setInterval(()=>{if(!$('adminView').hidden&&!document.hidden&&!labBusy&&!labState)labAction(labRefresh)},1000);
labControls();
