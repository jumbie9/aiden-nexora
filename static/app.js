const $=id=>document.getElementById(id);
let state={}, busy=false, noticeTimer;
function notice(s){$('notice').textContent=s;clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>$('notice').textContent='',7000)}
async function api(path,data,timeout=0){
  const opt=data===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-Nexora-Request':'1'},body:JSON.stringify(data)};
  const controller=timeout?new AbortController():null;
  if(controller)opt.signal=controller.signal;
  const timer=controller?setTimeout(()=>controller.abort(),timeout):null;
  try{
    const r=await fetch('/api/'+path,opt);
    const raw=await r.text();let j;
    try{j=JSON.parse(raw)}catch{throw Error('Server returned HTTP '+r.status+' without a valid AI response. Check Render logs.')}
    if(!r.ok)throw Error(typeof j.detail==='string'?j.detail:'Request failed (HTTP '+r.status+').');
    return j;
  }catch(e){
    if(e.name==='AbortError')throw Error('The response took too long. Check your connection and AI provider, then try again.');
    if(e instanceof TypeError)throw Error('Unable to reach Aether. Check your connection or Render service.');
    throw e;
  }finally{if(timer)clearTimeout(timer)}
}
function view(id){for(const v of ['chat','weather','studio','sim','admin']){$(v+'View').hidden=v!==id;$(v+'Tab').classList.toggle('selected',v===id)}if(id==='admin'){refresh();autoRefresh();crawlRefresh()};if(id==='studio')studioRefresh();if(id==='studio'||id==='admin')creativeRefresh()}
for(const v of ['chat','weather','studio','sim','admin'])$(v+'Tab').onclick=()=>view(v);
function bubble(who,text,sources=[],errors=[],image,chatId){document.querySelector('.welcome')?.remove();const b=document.createElement('div');b.className='bubble '+(who==='You'?'user':'assistant');const label=document.createElement('strong');label.textContent=who;b.append(label,document.createTextNode(text));if(image){const im=document.createElement('img');im.src=image;im.alt='Locally generated image';b.append(im)}if(sources.length||errors.length){const s=document.createElement('div');s.className='sources';const t=document.createElement('span');t.textContent='Retrieved evidence (not independently verified)';s.append(t);for(const x of sources){try{const u=new URL(x.url);if(u.protocol!=='https:'||u.username||u.password)continue}catch{continue}const a=document.createElement('a');a.href=x.url;a.target='_blank';a.rel='noopener noreferrer';a.textContent=(x.id?'['+x.id+'] ':'')+x.title+' — '+x.publisher;s.append(a);if(chatId&&x.rank_features){const r=document.createElement("div");r.className="source-rating";for(const useful of [true,false]){const b=document.createElement("button");b.className="quiet";b.textContent=useful?"Useful":"Not useful";b.onclick=async()=>{try{await api("feedback",{chat_id:chatId,source_id:x.id,useful});for(const peer of r.querySelectorAll("button"))peer.classList.remove("rated");b.classList.add("rated");notice("Source feedback saved")}catch(e){notice(e.message)}};r.append(b)}s.append(r)}}if(errors.length){const e=document.createElement('p');e.textContent=errors.join('; ');s.append(e)}b.append(s)}$('messages').append(b);$('messages').scrollTop=$('messages').scrollHeight}
let voiceGeneration=0,lastSpoken='',activeUtterance=null;
const canSpeak=()=>('speechSynthesis'in window)&&('SpeechSynthesisUtterance'in window);
function stopVoice(){voiceGeneration++;if(canSpeak())window.speechSynthesis.cancel();activeUtterance=null;$('avatar').classList.remove('speaking');$('voiceStatus').textContent='Voice on · automatic replies'}
function speechText(text){return text.replace(/\[\d+\]/g,'').replace(/[*#_`]/g,'').replace(/https?:\/\/\S+/g,'link').trim()}
function speak(text,remember=true){
  if(remember){lastSpoken=text;$('replayVoice').disabled=false}
  stopVoice();
  if(!canSpeak()){$('voiceStatus').textContent='Browser speech unavailable';notice('Try Chrome or Edge with speech support.');return}
  const synth=window.speechSynthesis, token=voiceGeneration;
  const clean=speechText(text);
  const chunks=clean.match(/.{1,170}(?:\s|$)|\S{1,170}/gs)||[];
  if(!chunks.length)return;
  const voices=synth.getVoices();
  const lang=document.documentElement.lang||'en';
  const voice=voices.find(x=>x.localService&&x.lang.startsWith(lang))||voices.find(x=>x.localService)||voices.find(x=>x.default&&x.lang.startsWith(lang))||voices.find(x=>x.lang.startsWith(lang))||voices.find(x=>x.default);
  $('voiceStatus').textContent='Starting speech…';
  let i=0;
  function next(){
    if(token!==voiceGeneration)return;
    if(i>=chunks.length){activeUtterance=null;$('avatar').classList.remove('speaking');$('voiceStatus').textContent='Voice on · automatic replies';return}
    const u=new SpeechSynthesisUtterance(chunks[i++]);activeUtterance=u;
    if(voice){u.voice=voice;u.lang=voice.lang}else u.lang=lang;
    u.onstart=()=>{if(token===voiceGeneration){$('avatar').classList.add('speaking');$('voiceStatus').textContent='Speaking…'}};
    u.onend=()=>{if(token===voiceGeneration)next()};
    u.onerror=()=>{if(token===voiceGeneration){activeUtterance=null;$('avatar').classList.remove('speaking');$('voiceStatus').textContent='Speech blocked or unavailable · press Replay';notice('Try Test voice or Replay to allow browser audio.')}};
    try{synth.speak(u);synth.resume()}catch(e){u.onerror()}
  }
  next();
}
if(canSpeak()){window.speechSynthesis.getVoices();window.speechSynthesis.addEventListener?.('voiceschanged',()=>window.speechSynthesis.getVoices())}
$('stopVoice').onclick=stopVoice;
$('testVoice').onclick=()=>speak('Hello! My voice is ready.',false);
$('replayVoice').onclick=()=>{if(lastSpoken)speak(lastSpoken,false)};
async function send(image=false){
  const q=$('question').value.trim();if(!q||busy)return;
  stopVoice();if(canSpeak()){window.speechSynthesis.getVoices();window.speechSynthesis.resume()}
  busy=true;$('send').disabled=$('image').disabled=true;$('question').value='';bubble('You',q);
  const started=Date.now();const label=image?'Generating image':'Thinking';$('presence').textContent=label+'…';
  const ticking=setInterval(()=>$('presence').textContent=label+'… '+Math.floor((Date.now()-started)/1000)+'s',1000);
  try{
    if(image){const job=await api('image',{question:q});const r=await waitImageJob(job.id);bubble('Aiden','Generated locally',[],[],r.url);speak('Your image is ready.')}
    else{const r=await api('chat',{question:q},state.provider==='ollama'?240000:75000);if(typeof r.answer!=='string'||!r.answer.trim())throw Error('The AI returned an empty response. Try another model.');bubble('Aiden',r.answer,r.sources||[],r.research_errors||[],undefined,r.chat_id);if(r.weather)attachWeather(r.weather,r.weather_query);speak(r.answer)}
  }catch(e){bubble('Aiden',e.message);speak(e.message);if(!$('question').value)$('question').value=q}
  finally{clearInterval(ticking);busy=false;$('send').disabled=$('image').disabled=false;$('presence').textContent='Ready';$('question').focus()}
}
$('chatForm').onsubmit=e=>{e.preventDefault();const q=$('question').value.trim();send(/^(generate|create|draw|make) (me )?(an? )?(image|picture|illustration|photo)\b/i.test(q))};$('image').onclick=()=>send(true);$('question').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('chatForm').requestSubmit()}};
async function refresh(){try{state=await api('status');$('provider').textContent=state.provider+' · '+(state.model||'not configured');$('statProvider').textContent=state.provider+' / '+state.model;$('statChat').textContent=state.conversations;$('statDocs').textContent=state.documents;$('researchStatus').textContent=!state.web_enabled?'Disabled in server configuration':state.paused?'Paused (cached library still available)':'Active · periodic public-source research';$('pause').textContent=state.paused?'Resume research':'Pause research';$('topics').value=state.topics.join('\n');$('candidate').value=state.proposal.source||state.ranking;$('proposalStatus').textContent=(state.proposal.status||'No proposal')+'\n'+(state.proposal.detail||'');$('apply').disabled=state.proposal.status!=='passed';$('activity').replaceChildren();for(const a of state.activity){const line=document.createElement('div');line.className='activity-row';line.textContent=a.at+' · '+a.event+' — '+a.details;$('activity').append(line)}}catch(e){notice(e.message)}}
async function act(button,path,data,after=refresh){button.disabled=true;try{const r=await api(path,data);await after(r);notice('Completed: '+path)}catch(e){notice(e.message)}finally{button.disabled=false;if(button.id==='apply')button.disabled=state.proposal?.status!=='passed'}}
$('refresh').onclick=refresh;$('pause').onclick=()=>act($('pause'),'pause',{paused:!state.paused});$('saveTopics').onclick=()=>act($('saveTopics'),'topics',{topics:$('topics').value.split('\n').filter(Boolean)});$('runResearch').onclick=()=>act($('runResearch'),'research',{question:$('researchTopic').value},async r=>{$('researchResult').textContent=r.sources.map(x=>x.title+' — '+x.publisher).concat(r.errors).join('\n');await refresh()});$('propose').onclick=()=>act($('propose'),'propose',{question:$('goal').value});$('submitCandidate').onclick=()=>act($('submitCandidate'),'candidate',{source:$('candidate').value});$('sandbox').onclick=()=>act($('sandbox'),'test',{});$('apply').onclick=()=>{if(confirm('Apply the tested ranking source?'))act($('apply'),'apply',{sha256:state.proposal.sha256})};$('rollback').onclick=()=>{if(confirm('Restore the previous ranking revision?'))act($('rollback'),'rollback',{})};
function addOption(name='',p=.5,s=100,f=-50){const r=document.createElement('div');r.className='scenario-row';for(const [label,value,type] of [['Option',name,'text'],['Probability (0–1)',p,'number'],['Success payoff',s,'number'],['Failure payoff',f,'number']]){const l=document.createElement('label');l.textContent=label;const i=document.createElement('input');i.type=type;i.value=value;if(type==='number')i.step='any';l.append(i);r.append(l)}$('scenarioRows').append(r)}
addOption('Option A',.65,100,-40);addOption('Option B',.45,140,-20);$('addOption').onclick=()=>{if($('scenarioRows').children.length<10)addOption()};$('compare').onclick=async()=>{try{const options=Array.from($('scenarioRows').children).map(r=>{const a=r.querySelectorAll('input');if([...a].some(i=>i.value===''))throw Error('Fill all option fields');return{name:a[0].value,probability:Number(a[1].value),success:Number(a[2].value),failure:Number(a[3].value)}});const result=await api('scenario',{options});$('results').replaceChildren();for(const x of result){const el=document.createElement('div');el.className='result';el.textContent=x.name+' · Expected value '+x.expected+' · With probability −10 pts: '+x.low_probability_expected+' · +10 pts: '+x.high_probability_expected;$('results').append(el)}}catch(e){notice(e.message)}};
(async()=>{await refresh();try{for(const r of await api('history')){bubble('You',r.question);bubble('Aiden',r.answer,JSON.parse(r.sources),[],undefined,r.id)}}catch(e){notice(e.message)}})();
