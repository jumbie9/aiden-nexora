async function discoveryRefresh(){
 try{
  const s=await api('discovery');
  $('discoveryStatus').textContent=(s.enabled?(s.running?'Researching…':'Active · automatic subjects'):(!s.background_configured?'Disabled by hosting configuration (AETHER_BACKGROUND_RESEARCH=1 required)':'Paused'))+' · '+(s.counts.learned||0)+' learned · '+(s.counts.queued||0)+' queued · '+(s.counts['no sources']||0)+' without sources · every '+Math.round(s.interval_seconds/60)+' min';
  $('discoveryCurrent').textContent=s.last.topic?'Last subject: '+s.last.topic+' · '+s.last.status+' · '+(s.last.documents||0)+' retrieved sources':'Waiting for first automatic research cycle';
  $('discoveryEnable').disabled=!s.online||!s.background_configured||s.configured;$('discoveryPause').disabled=!s.configured;$('discoveryRun').disabled=!s.enabled||s.running;
  const study=s.directed_study||{targets:[],total:0,evidence_records:0};
  $('studySummary').textContent=study.total?study.total+' requested subjects · '+study.evidence_records+' saved source records':'In chat, ask Aiden to learn about a public subject.';
  const targetList=$('studyTargets');targetList.replaceChildren();
  for(const x of study.targets){const d=document.createElement('div');d.className='activity-row';d.textContent=x.title+' · '+x.state+' · '+x.sources+' source records · next: '+x.phase+(x.next_due>Date.now()/1000?' · due '+new Date(x.next_due*1000).toLocaleString():'');targetList.append(d)}
  const list=$('discoveryHistory');list.replaceChildren();
  for(const x of s.recent){const d=document.createElement('div');d.className='activity-row';d.textContent=x.title+' · '+x.origin+' · '+x.state+' · '+x.documents+' source records';list.append(d)}
 }catch(e){$('discoveryStatus').textContent=e.message}
}
$('discoveryEnable').onclick=async()=>{try{await api('discovery/configure',{enabled:true});await discoveryRefresh()}catch(e){notice(e.message)}};
$('discoveryPause').onclick=async()=>{try{await api('discovery/configure',{enabled:false});await discoveryRefresh()}catch(e){notice(e.message)}};
$('discoveryRun').onclick=async()=>{const b=$('discoveryRun');b.disabled=true;try{await api('discovery/run',{},60000);await discoveryRefresh()}catch(e){notice(e.message)}finally{b.disabled=false}};
setInterval(()=>{if(!$('adminView').hidden&&!document.hidden)discoveryRefresh()},15000);
