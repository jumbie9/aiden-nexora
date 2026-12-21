async function languagesRefresh(){
 try{
  const s=await api('languages'),h=s.counts.human,c=s.counts.computer;
  const total=x=>Object.values(x).reduce((a,b)=>a+b,0);
  $('languageStatus').textContent=(s.enabled?(s.running?'Studying…':'Active · automatic study'):(!s.background_configured?'Disabled by server configuration':'Paused or offline'))+' · one lesson per '+Math.round(s.interval_seconds/60)+' min while server is awake';
  $('languageHuman').textContent=h.indexed.toLocaleString()+' / '+total(h).toLocaleString()+' human-language references indexed';
  $('languageCode').textContent=c.indexed.toLocaleString()+' / '+total(c).toLocaleString()+' computer-language / notation references indexed';
  $('languageTests').textContent=s.starter_samples+' example cards · '+s.sample_passes+' narrow model tests passed · automatic model tests '+(s.model_tests?'on':'off');
  $('languageLast').textContent=s.last.name?'Last study: '+s.last.name+' · '+s.last.status+' · '+s.last.detail:'Waiting for first study cycle';
  const a=s.assessment,t=s.training;
  $('assessmentState').textContent=(a.enabled?'Automatic checks active':'Checks disabled or model ineligible')+' · '+a.model+' · '+a.daily_used+'/'+a.daily_limit+' attempts today';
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
  $('languageRun').disabled=!s.enabled||s.running;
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
$('languageRun').onclick=async()=>{const b=$('languageRun');b.disabled=true;try{await api('languages/run',{},90000)}catch(e){notice(e.message)}finally{await languagesRefresh()}};
setInterval(()=>{if(!$('adminView').hidden&&!document.hidden)languagesRefresh()},15000);

$('assessmentOn').onclick=async()=>{try{await api('languages/assessment',{enabled:true});await languagesRefresh()}catch(e){notice(e.message)}};
$('assessmentOff').onclick=async()=>{try{await api('languages/assessment',{enabled:false});await languagesRefresh()}catch(e){notice(e.message)}};
$('trainingResume').onclick=async()=>{try{await api('languages/training/pause',{enabled:false});await languagesRefresh()}catch(e){notice(e.message)}};
$('trainingStop').onclick=async()=>{try{await api('languages/training/pause',{enabled:true});await languagesRefresh()}catch(e){notice(e.message)}};
$('trainingRollback').onclick=async()=>{if(confirm('Restore the base model and pause scheduled local training?'))try{await api('languages/training/rollback',{});await languagesRefresh()}catch(e){notice(e.message)}};
