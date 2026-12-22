async function languagesRefresh(){
 try{
  const s=await api('languages'),h=s.counts.human,c=s.counts.computer;
  const total=x=>Object.values(x).reduce((a,b)=>a+b,0);
  $('languageStatus').textContent=(s.enabled?(s.running?'Studying…':'Active · automatic study'):(!s.background_configured?'Disabled by server configuration':'Paused or offline'))+' · up to '+(s.batch_size||1)+' targets per round · '+(s.parallel_fetches||1)+' concurrent reference fetches · '+Math.round(s.interval_seconds/60)+' min between rounds';
  $('languageHuman').textContent=h.indexed.toLocaleString()+' / '+total(h).toLocaleString()+' human-language references indexed';
  $('languageCode').textContent=c.indexed.toLocaleString()+' / '+total(c).toLocaleString()+' computer-language / notation references indexed';
  $('languageTests').textContent=s.starter_samples+' example cards · '+s.sample_passes+' narrow model tests passed · automatic model tests '+(s.model_tests?'on':'off');
  const active=s.active_batch||{},batch=s.last_batch||{};
  if(s.cooldown_seconds>0)$('languageStatus').textContent+=' · Public source cooldown: '+Math.ceil(s.cooldown_seconds/60)+' min remaining';
  const names=rows=>(rows||[]).map(x=>x.name).join(', ');
  $('languageActive').textContent=active.targets?.length?'Current batch: '+names(active.targets)+(active.fetching?.length?' · Fetching now: '+names(active.fetching):' · Processing results'):'Language study, public discovery and diagnostic checks have independent schedules.';
  const requested=s.requested_targets||[];
  $('languageRequested').textContent=requested.length?requested.map(x=>x.name+' · '+(x.state==='indexed'?'reference indexed':x.state==='retry'?'retry scheduled':'queued')).join(' | ')+(s.requested_count>requested.length?' · Showing '+requested.length+' of '+s.requested_count:''):'Ask Aiden to learn a specific language in chat.';
  $('languageLast').textContent=batch.at?'Last batch: '+batch.at+' · '+batch.status+' · '+batch.attempted+'/'+batch.selected+' attempted · '+batch.indexed+' sources indexed · '+batch.retry+' to retry'+(batch.results?.length?' · '+names(batch.results):''):s.last.name?'Last study: '+s.last.name+' · '+s.last.status+' · '+s.last.detail:'Waiting for first study batch';
  const a=s.assessment,t=s.training,d=s.discovery_lane;
  if(d)$('languageActive').textContent+=' · Public discovery: '+(d.running?'researching':d.enabled?'scheduled':'paused')+' · Diagnostics: '+(a.running?'checking':a.enabled?'scheduled':'paused');
  $('assessmentState').textContent=(a.running?'Diagnostic in progress':a.enabled?'Automatic checks active':'Checks disabled or model ineligible')+' · '+a.model+' · '+a.daily_used+'/'+a.daily_limit+' attempts today';
  $('assessmentScore').textContent=a.passed+' passed / '+a.completed+' completed / '+a.cases+' items · '+a.unavailable+' unavailable · '+a.tested_subjects+' subjects assessed · '+a.sample_complete_subjects+' with all available samples passed';
  $('assessmentOff').disabled=!a.enabled;
  $('assessmentOn').disabled=a.enabled;
  const coverage=$('assessmentCoverage');coverage.replaceChildren();
  for(const [name,x] of Object.entries(a.coverage)){
   const item=document.createElement('div');item.className='activity-row';item.textContent=name+' · '+x.stage+' · '+x.passed+' passed, '+x.failed+' failed, '+x.unavailable+' unavailable / '+x.total+' samples · '+Object.entries(x.skills).map(([skill,v])=>skill+' '+v.passed+'/'+v.total).join(' · ');coverage.append(item)
  }
  $('trainingState').textContent=(t.running?'Training candidate…':t.enabled?'Scheduled local training enabled':t.available?'Training paused':'Local CUDA training not enabled on this host')+' · '+(t.active?'Adapter active':'Base model');
  $('trainingResult').textContent=t.last.detail||'No training run recorded.';
  $('trainingResume').disabled=!t.available||t.enabled;
  $('trainingStop').disabled=!t.available||!t.enabled;
  $('trainingRollback').disabled=!t.available&&!t.active;
  $('languageResume').disabled=s.configured||!s.online||!s.background_configured;
  $('languagePause').disabled=!s.configured;
  $('languageRun').disabled=!s.enabled||s.running||s.cooldown_seconds>0;
  const box=$('languageRecent');box.replaceChildren();
  for(const r of s.recent){
   const row=document.createElement('div');row.className='activity-row';
   row.textContent=r.name+' · '+r.kind+' · '+r.detail+' · '+r.benchmark+(r.benchmark_model?' ('+r.benchmark_model+')':'');
   if(r.url&&r.url.startsWith('https://en.wikipedia.org/wiki/')){const a=document.createElement('a');a.href=r.url;a.textContent=' Source';a.target='_blank';a.rel='noopener noreferrer';row.append(a)}
   box.append(row);
  }
 }catch(e){$('languageStatus').textContent=e.message}
}
$('languageResume').onclick=async()=>{try{await api('languages/configure',{enabled:true});await languagesRefresh()}catch(e){notice(e.message)}};
$('languagePause').onclick=async()=>{try{await api('languages/configure',{enabled:false});await languagesRefresh()}catch(e){notice(e.message)}};
$('languageRun').onclick=async()=>{const b=$('languageRun');b.disabled=true;try{await api('languages/run',{},180000)}catch(e){notice(e.message)}finally{await languagesRefresh()}};
setInterval(()=>{if(!$('adminView').hidden&&!document.hidden)languagesRefresh()},15000);

$('assessmentOn').onclick=async()=>{try{await api('languages/assessment',{enabled:true});await languagesRefresh()}catch(e){notice(e.message)}};
$('assessmentOff').onclick=async()=>{try{await api('languages/assessment',{enabled:false});await languagesRefresh()}catch(e){notice(e.message)}};
$('trainingResume').onclick=async()=>{try{await api('languages/training/pause',{enabled:false});await languagesRefresh()}catch(e){notice(e.message)}};
$('trainingStop').onclick=async()=>{try{await api('languages/training/pause',{enabled:true});await languagesRefresh()}catch(e){notice(e.message)}};
$('trainingRollback').onclick=async()=>{if(confirm('Restore the base model and pause scheduled local training?'))try{await api('languages/training/rollback',{});await languagesRefresh()}catch(e){notice(e.message)}};
