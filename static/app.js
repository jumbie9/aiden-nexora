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
function view(id){$('labNav').hidden=id==='chat';for(const v of ['chat','weather','studio','sim','admin']){$(v+'View').hidden=v!==id;$(v+'Tab').classList.toggle('selected',v===id)}if(id==='admin'){refresh();autoRefresh();crawlRefresh();discoveryRefresh();if(typeof languagesRefresh==='function')languagesRefresh();if(typeof cognitiveRefresh==='function')cognitiveRefresh()};if(id==='studio')studioRefresh();if(id==='studio'||id==='admin')creativeRefresh()}
for(const v of ['chat','weather','studio','sim','admin'])$(v+'Tab').onclick=()=>view(v);
function bubble(who,text,sources=[],errors=[],image,chatId){document.querySelector('.welcome')?.remove();const b=document.createElement('div');b.className='bubble '+(who==='You'?'user':'assistant');const label=document.createElement('strong');label.textContent=who;const replyText=document.createTextNode(text);b.append(label,replyText);b.replyText=replyText;if(image){const im=document.createElement('img');im.src=image;im.alt='Generated image';b.append(image.startsWith("data:image/png;base64,")&&globalThis.AidenBrowserImages?globalThis.AidenBrowserImages.attach(im,true):window.AidenImages.attach(im,true))}if(sources.length||errors.length){const s=document.createElement('div');s.className='sources';const t=document.createElement('span');t.textContent='Retrieved evidence (not independently verified)';s.append(t);for(const x of sources){try{const u=new URL(x.url);if(u.protocol!=='https:'||u.username||u.password)continue}catch{continue}const a=document.createElement('a');a.href=x.url;a.target='_blank';a.rel='noopener noreferrer';a.textContent=(x.id?'['+x.id+'] ':'')+x.title+' — '+x.publisher+(x.origin?' ('+x.origin+')':'');s.append(a);if(chatId&&x.rank_features){const r=document.createElement("div");r.className="source-rating";for(const useful of [true,false]){const b=document.createElement("button");b.className="quiet";b.textContent=useful?"Useful":"Not useful";b.onclick=async()=>{try{await api("feedback",{chat_id:chatId,source_id:x.id,useful});for(const peer of r.querySelectorAll("button"))peer.classList.remove("rated");b.classList.add("rated");notice("Source feedback saved")}catch(e){notice(e.message)}};r.append(b)}s.append(r)}}if(errors.length){const e=document.createElement('p');e.textContent=errors.join('; ');s.append(e)}b.append(s)}$('messages').append(b);$('messages').scrollTop=$('messages').scrollHeight;return b}
let voiceGeneration=0,lastSpoken='',lastTone='neutral',activeUtterance=null,pendingFinish=null,voiceWatchdog=null;
const canSpeak=()=>('speechSynthesis'in window)&&('SpeechSynthesisUtterance'in window);
function stopVoice(){
  voiceGeneration++;clearTimeout(voiceWatchdog);
  if(canSpeak())window.speechSynthesis.cancel();
  activeUtterance=null;$('avatar').classList.remove('speaking');$('voiceStatus').textContent='Voice on · automatic replies';
  const finish=pendingFinish;pendingFinish=null;if(finish)finish();
}
function speechText(text){return text.replace(/\[\d+\]/g,'').replace(/[*#_`]/g,'').replace(/https?:\/\/\S+/g,'link').trim()}
function speak(text,remember=true,style="neutral",progress=null,complete=null){
  if(remember){lastSpoken=text;lastTone=style;$('replayVoice').disabled=false}
  stopVoice();
  const clean=speechText(text);
  pendingFinish=complete;
  if(!canSpeak()||!clean){
    $('voiceStatus').textContent=canSpeak()?'Voice on · automatic replies':'Browser speech unavailable · text shown';
    const finish=pendingFinish;pendingFinish=null;if(finish)finish();return
  }
  const synth=window.speechSynthesis,token=voiceGeneration;
  const chunks=[...clean.matchAll(/.{1,170}(?:\s|$)|\S{1,170}/gs)];
  const voices=synth.getVoices(),lang=document.documentElement.lang||'en';
  const localVoice=voices.find(x=>x.localService&&x.lang.startsWith(lang))||voices.find(x=>x.localService);
  if((state.provider==='native'||state.provider==='ollama'||state.preferences?.inference_mode==='local'||globalThis.AidenBrowserChat?.active())&&!localVoice){$('voiceStatus').textContent='No local browser voice · text shown';const done=pendingFinish;pendingFinish=null;if(done)done();return}
  const voice=localVoice||voices.find(x=>x.default&&x.lang.startsWith(lang))||voices.find(x=>x.lang.startsWith(lang))||voices.find(x=>x.default);
  $('voiceStatus').textContent='Starting speech…';
  let i=0,revealed=0;
  function reveal(end){if(token!==voiceGeneration)return;revealed=Math.max(revealed,Math.min(clean.length,end));if(progress)progress(clean.slice(0,revealed))}
  function finish(failed){
    if(token!==voiceGeneration)return;
    clearTimeout(voiceWatchdog);activeUtterance=null;voiceGeneration++;
    if(failed)synth.cancel();
    $('avatar').classList.remove('speaking');
    $('voiceStatus').textContent=failed?'Speech unavailable · text shown · press Replay':'Voice on · automatic replies';
    const done=pendingFinish;pendingFinish=null;if(done)done();
    if(failed)notice('Speech timing or playback unavailable. Full reply shown; try Replay.');
  }
  function next(){
    if(token!==voiceGeneration)return;
    if(i>=chunks.length){finish(false);return}
    const chunk=chunks[i++],part=chunk[0],offset=chunk.index;
    const u=new SpeechSynthesisUtterance(part);activeUtterance=u;
    if(voice){u.voice=voice;u.lang=voice.lang}else u.lang=lang;
    const prosody={supportive:[.90,.97],warm:[1.02,1.04],thoughtful:[.96,1]};const [rate,pitch]=prosody[style]||[1,1];u.rate=rate;u.pitch=pitch;
    u.onstart=()=>{if(token===voiceGeneration){$('avatar').classList.add('speaking');$('voiceStatus').textContent='Speaking…';clearTimeout(voiceWatchdog);voiceWatchdog=setTimeout(()=>finish(true),Math.max(16000,part.length*240+5000))}};
    // Boundary points to the START of the next word; reveal only words already spoken.
    u.onboundary=e=>{if(token===voiceGeneration&&(!e.name||e.name==='word')&&Number.isFinite(e.charIndex))reveal(offset+Math.max(0,Math.min(part.length,e.charIndex)))};
    // Browsers without word events reveal completed chunks when the voice finishes them.
    u.onend=()=>{if(token===voiceGeneration){clearTimeout(voiceWatchdog);reveal(offset+part.length);next()}};
    u.onerror=()=>finish(true);
    voiceWatchdog=setTimeout(()=>finish(true),12000);
    try{synth.speak(u);synth.resume()}catch(e){finish(true)}
  }
  next();
}
function spokenReply(text,sources=[],errors=[],image,chatId,tone="neutral",weatherData=null,weatherQuery=null,freshness=null,artifacts=[]){
  if(state.preferences?.voice===false||state.preferences?.reveal==='instant'){
    stopVoice();lastSpoken=text;lastTone=tone;$('replayVoice').disabled=false;
    const b=bubble('Aiden',text,sources,errors,image,chatId);if(weatherData)attachWeather(weatherData,weatherQuery);
    if(freshness)attachFreshness(b,freshness);if(artifacts.length)attachArtifacts(b,artifacts);
    if(state.preferences?.voice!==false)speak(text,true,tone);else $('voiceStatus').textContent='Automatic voice off · press Replay';
    return;
  }
  const placeholder=bubble('Aiden','');
  function update(part){if(placeholder?.replyText)placeholder.replyText.nodeValue=part;$('messages').scrollTop=$('messages').scrollHeight}
  function done(){placeholder?.remove?.();const b=bubble('Aiden',text,sources,errors,image,chatId);if(weatherData)attachWeather(weatherData,weatherQuery);if(freshness)attachFreshness(b,freshness);if(artifacts.length)attachArtifacts(b,artifacts)}
  speak(text,true,tone,update,done);
}
function attachWebsite(b,item){
  const match=/^\/api\/artifacts\/([a-f0-9]{32}\.html)$/.exec(item.url);
  if(!match)return;
  const panel=document.createElement('section');panel.className='web-preview';
  const top=document.createElement('div');top.className='web-preview-head';
  const label=document.createElement('h3');label.textContent='Website preview';top.append(label);
  const download=document.createElement('a');download.href=item.url;download.download='Aiden-website.html';download.className='button quiet';download.textContent='Download HTML';top.append(download);
  const frame=document.createElement('iframe');frame.setAttribute('sandbox','');frame.setAttribute('referrerpolicy','no-referrer');frame.setAttribute('loading','lazy');frame.title='Isolated static webpage preview';frame.src='/api/website-preview/'+match[1];
  const details=document.createElement('details');details.className='web-source';
  const summary=document.createElement('summary');summary.textContent='View HTML source';
  const pre=document.createElement('pre');pre.textContent='Open to load source…';
  const copy=document.createElement('button');copy.className='quiet';copy.type='button';copy.textContent='Copy HTML';copy.disabled=true;
  let content='',loading=false;
  copy.onclick=async()=>{try{await navigator.clipboard.writeText(content);notice('HTML copied')}catch(e){notice('Clipboard unavailable. Select and copy the HTML source manually.')}};
  details.ontoggle=async()=>{
    if(!details.open||content||loading)return;
    loading=true;pre.textContent='Loading source…';
    try{
      const result=await fetch(item.url,{credentials:'same-origin'});
      if(!result.ok)throw Error('Source is no longer available.');
      content=await result.text();pre.textContent=content;copy.disabled=false;
    }catch(e){pre.textContent=e.message||'Could not load source.';copy.disabled=true}
    finally{loading=false}
  };
  details.append(summary,copy,pre);
  const foot=document.createElement('small');foot.textContent='Static HTML/CSS · scripts, external requests and forms disabled.';
  panel.append(top,frame,details,foot);b.append(panel);
}
function attachArtifacts(b,artifacts){if(!b||!artifacts.length)return;const row=document.createElement('div');row.className='sources';for(const item of artifacts){if(item.kind==='browser_code'&&globalThis.AidenBrowserCode){globalThis.AidenBrowserCode.attach(b,item);continue;}if(item.kind==='browser_website'&&globalThis.AidenBrowserWorkspace){globalThis.AidenBrowserWorkspace.attach(b,item);continue;}if(typeof item.url!=='string')continue;if(/^\/api\/code-lab\/download\/[a-f0-9]{32}$/.test(item.url)){const a=document.createElement('a');a.href=item.url;a.download='aiden_program.py';a.textContent='Download Python source';row.append(a);continue;}if(/^\/api\/artifacts\/[a-f0-9]{32}\.html$/.test(item.url)){attachWebsite(b,item);continue}if(!/^\/api\/artifacts\/[a-f0-9]{32}\.(pdf|docx|md|txt)$/.test(item.url))continue;const a=document.createElement('a');a.href=item.url;a.download=item.name;a.textContent='Download '+item.name;row.append(a)}if(row.children.length)b.append(row)}
function attachFreshness(b,value){if(!b)return;const label=document.createElement('small');label.className='freshness-label';label.textContent=({unavailable:'Current data unavailable',retrieved_now_not_verified:'Sources retrieved for this reply · publication freshness not verified',unverified_or_offline:'No live source retrieved',provider_report:'Provider report · check data timestamp',local:'Local calculation or stored information',browser_unverified:'Browser-generated · not independently verified',browser_neural_image:'Vision Mini · trained on synthetic landscapes · not saved to server',browser_illustration:'Procedural illustration · generated on this device · not saved to server',browser_memory:'Device memory · not server knowledge',browser_code:'Browser code draft · not executed or verified',browser_website:'Local HTML template · generated on this device · not saved to server'})[value]||'See source details';b.append(label)}
if(canSpeak()){window.speechSynthesis.getVoices();window.speechSynthesis.addEventListener?.('voiceschanged',()=>window.speechSynthesis.getVoices())}
$('stopVoice').onclick=stopVoice;
$('testVoice').onclick=()=>speak('Hello! My voice is ready.',false);
$('replayVoice').onclick=()=>{if(lastSpoken)speak(lastSpoken,false,lastTone)};
async function send(image=false){
  const q=$('question').value.trim();if(!q||busy)return;const browser=globalThis.AidenBrowserChat?.active();const localTools=browser||state.provider==='browser';
  stopVoice();if(canSpeak()){window.speechSynthesis.getVoices();window.speechSynthesis.resume()}
  busy=true;$('send').disabled=$('image').disabled=true;$('question').value='';bubble('You',q);
  const started=Date.now();let label=image?'Generating image':'Thinking';$('presence').textContent=label+'…';
  const ticking=setInterval(()=>$('presence').textContent=label+'… '+Math.floor((Date.now()-started)/1000)+'s',1000);
  try{
    const neural=globalThis.AidenVisionMini?.request(q,image);
    if(neural!==null&&neural!==undefined){
      if(!neural)throw Error('Specify a tree, forest, mountains or sunset.');
      label='Generating neural landscape';$('presence').textContent=label+'…';
      const generated=await globalThis.AidenVisionMini.generate(neural);
      spokenReply('Here is a Vision Mini neural illustration. Native 96 × 64, upscaled to 768 × 512. Seed '+generated.seed+'.',[],[],generated.png,undefined,'neutral',null,null,'browser_neural_image');return;
    }
    const routed=localTools?globalThis.AidenBrowserImages?.route(q,image,state.image_backend):null;
    const localWork=localTools&&!image&&!routed?globalThis.AidenBrowserWorkspace?.route(q):null;
    if(localTools&&!globalThis.AidenBrowserImages&&(image||/^(?:(?:please|can you|could you|would you)\s+)?(?:(?:generate|create|make|produce|design|render)\b.*\b(?:image|picture|photo|illustration|artwork|drawing)\b|(?:draw|paint|sketch)\b)/i.test(q)))throw Error('Local image tool did not load. Refresh Aiden and check that the latest release includes static/browser_images.js. No text-model fallback.');
    if(localTools&&!image&&!routed&&!globalThis.AidenBrowserWorkspace&&/^(?:(?:please|can you|could you|would you)\s+)?(?:remember\b|forget\b|(?:what(?:'s| is) my name)\b|(?:write|create|generate|build|make|design|produce|code)\b.*\b(?:website|webpage|web page|HTML|landing page|portfolio site)\b)/i.test(q))throw Error('Local website and memory tools did not load. Refresh Aiden and verify static/browser_workspace.js. No text-model fallback.');
    const codeWork=localTools&&!image&&!routed?await globalThis.AidenBrowserCode?.route(q,localWork):null;
    const r=routed||codeWork||localWork||(image?await api('image/prepare',{question:q}):browser?await globalThis.AidenBrowserChat.reply(q):await api('chat',{question:q},330000));
    if(r.mode==='browser_tool'){spokenReply(r.answer,[],[],undefined,undefined,'neutral',null,null,r.freshness,r.artifacts||[]);return;}
    if(r.mode==='browser_illustration'){
      const png=globalThis.AidenBrowserImages.render(r.spec,r.prompt);
      spokenReply('Here is your locally drawn illustration.',[],[],png,undefined,'neutral',null,null,'browser_illustration');
      return;
    }
    if(r.mode==='browser_image_message'){spokenReply(r.answer);return;}
    if(r.mode==='browser_image_engine'){
      const own=r.provider==='independent';
      if(!confirm('Generate through '+(own?'your independent image engine':'the server’s local image engine')+'? Your image prompt will be sent to that engine. No external AI fallback.')){spokenReply('Image generation cancelled.');$('question').value=q;return;}
      label='Generating image';$('presence').textContent=label+'…';
      const job=await api('browser-image',{question:r.prompt,provider:r.provider,confirmed:true});
      const result=await waitImageJob(job.id);
      spokenReply('Your image is ready.',[],[],result.url);return;
    }
    if(r.mode==='workflow'){
      let imageUrl;const errors=[...(r.research_errors||[]),...(r.workflow_errors||[])];
      if(r.image_prompt!==undefined){
        if(!r.image_prompt||!r.image_backend?.available)errors.push(r.image_backend?.reason||'Image prompt missing.');
        else{
          const cloud=['openrouter','cloudflare','independent'].includes(r.image_backend.provider);
          if(cloud&&!confirm('Generate the requested image through '+r.image_backend.provider+'? Your prompt is sent to this provider; plan limits or charges may apply.'))errors.push('Image generation cancelled; other results retained.');
          else try{label='Generating image';$('presence').textContent=label+'…';const job=await api('image',{question:r.image_prompt,confirm_cloud:cloud});imageUrl=(await waitImageJob(job.id)).url}catch(e){errors.push('Image generation failed: '+e.message)}
        }
      }
      spokenReply(r.answer||'No written response available.',r.sources||[],errors,imageUrl,r.chat_id,r.tone||'neutral',r.weather,r.weather_query,r.freshness,r.artifacts||[]);
    }else if(r.mode==='image_request'){
      if(!r.image_prompt||!r.image_backend?.available){spokenReply(r.answer);if(r.image_prompt)$('question').value=q;return}
      const cloud=['openrouter','cloudflare','independent'].includes(r.image_backend.provider);
      if(cloud&&!confirm('Generate through '+r.image_backend.provider+' ('+(r.image_backend.model||'configured model')+')? This sends your image prompt to the selected engine; third-party plans may have charges.')){spokenReply('Image generation cancelled.');$('question').value=q;return}
      label='Generating image';$('presence').textContent=label+'…';
      const job=await api('image',{question:r.image_prompt,confirm_cloud:cloud});
      const result=await waitImageJob(job.id);
      spokenReply('Your image is ready.',[],[],result.url);
    }else{if(typeof r.answer!=='string'||!r.answer.trim())throw Error('The AI returned an empty response. Try another model.');spokenReply(r.answer,r.sources||[],r.research_errors||[],undefined,r.chat_id,r.tone||"neutral",r.weather,r.weather_query,r.freshness)}
  }catch(e){spokenReply(e.message);if(!$('question').value)$('question').value=q}
  finally{clearInterval(ticking);busy=false;$('send').disabled=$('image').disabled=false;$('presence').textContent='Ready';$('question').focus()}
}
$('chatForm').onsubmit=e=>{e.preventDefault();send(false)};$('image').onclick=()=>send(true);$('question').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('chatForm').requestSubmit()}};
async function refresh(){try{state=await api('status');if(state.capabilities&&$('toolStatus')){const c=state.capabilities;$('toolStatus').textContent='Saved notes: '+c.memory_count+' · Public web: '+(c.web_available?'enabled':'disabled or paused')+' · General search: '+(c.general_search_configured?'configured':'optional')+' · Stock quotes: '+(c.stock_quotes_configured?'configured':'not configured')+' · Numeric Python: ready';}if(state.deployment){const d=state.deployment;$('deploymentStatus').textContent='Aether '+d.version+' · '+d.profile+' · '+(d.storage==='ephemeral'?'Temporary cloud storage — export before restart':d.storage+' storage')+(d.provider_configured===false?' · Provider key missing':'')+(d.code_changes_local_only?' · Manual Docker testing and application are local only':'');$('sandbox').disabled=!!d.code_changes_local_only;$('rollback').disabled=!!d.code_changes_local_only;}if(state.native){$('nativeStatus').textContent='Native '+state.native.backend+' · '+state.native.model+' · '+(state.native.ready?'model ready':'model missing');$('micRecord').hidden=!state.native.whisper_ready;$('nativeModels').textContent='Available model files: '+state.native.models.map(m=>m.id+' — '+(m.installed?'ready':'not downloaded')).join(' · ')}if(state.host){$('hostStatus').textContent='Server online · '+Math.round(state.host.free_bytes/1073741824)+' GB free · '+state.host.images+' stored images · '+Math.floor(state.host.uptime_seconds/60)+' min uptime'}$('provider').textContent=globalThis.AidenBrowserChat?.label()||state.provider+' · '+(state.model||'not configured');$('statProvider').textContent=state.provider+' / '+state.model;$('statChat').textContent=state.conversations;$('statDocs').textContent=state.documents;$('researchStatus').textContent=!state.web_enabled?'Disabled in server configuration':!state.deployment?.background_research?'Background research disabled by deployment profile':state.paused?'Paused (cached library still available)':'Active · independent public-source research';$('pause').textContent=state.paused?'Resume research':'Pause research';$('candidate').value=state.proposal.source||state.ranking;$('proposalStatus').textContent=(state.proposal.status||'No proposal')+'\n'+(state.proposal.detail||'');$('apply').disabled=state.proposal.status!=='passed'||!!state.deployment?.code_changes_local_only;$('activity').replaceChildren();for(const a of state.activity){const line=document.createElement('div');line.className='activity-row';line.textContent=a.at+' · '+a.event+' — '+a.details;$('activity').append(line)}}catch(e){notice(e.message)}}
async function act(button,path,data,after=refresh){button.disabled=true;try{const r=await api(path,data);await after(r);notice('Completed: '+path)}catch(e){notice(e.message)}finally{button.disabled=false;if(button.id==='apply')button.disabled=state.proposal?.status!=='passed'}}
$('refresh').onclick=refresh;$('pause').onclick=()=>act($('pause'),'pause',{paused:!state.paused});$('runResearch').onclick=()=>act($('runResearch'),'research',{question:$('researchTopic').value},async r=>{$('researchResult').textContent=r.sources.map(x=>x.title+' — '+x.publisher).concat(r.errors).join('\n');await refresh()});$('propose').onclick=()=>act($('propose'),'propose',{question:$('goal').value});$('submitCandidate').onclick=()=>act($('submitCandidate'),'candidate',{source:$('candidate').value});$('sandbox').onclick=()=>act($('sandbox'),'test',{});$('apply').onclick=()=>{if(confirm('Apply the tested ranking source?'))act($('apply'),'apply',{sha256:state.proposal.sha256})};$('rollback').onclick=()=>{if(confirm('Restore the previous ranking revision?'))act($('rollback'),'rollback',{})};
function addOption(name='',p=.5,s=100,f=-50){const r=document.createElement('div');r.className='scenario-row';for(const [label,value,type] of [['Option',name,'text'],['Probability (0–1)',p,'number'],['Success payoff',s,'number'],['Failure payoff',f,'number']]){const l=document.createElement('label');l.textContent=label;const i=document.createElement('input');i.type=type;i.value=value;if(type==='number')i.step='any';l.append(i);r.append(l)}$('scenarioRows').append(r)}
addOption('Option A',.65,100,-40);addOption('Option B',.45,140,-20);$('addOption').onclick=()=>{if($('scenarioRows').children.length<10)addOption()};$('compare').onclick=async()=>{try{const options=Array.from($('scenarioRows').children).map(r=>{const a=r.querySelectorAll('input');if([...a].some(i=>i.value===''))throw Error('Fill all option fields');return{name:a[0].value,probability:Number(a[1].value),success:Number(a[2].value),failure:Number(a[3].value)}});const result=await api('scenario',{options});$('results').replaceChildren();for(const x of result){const el=document.createElement('div');el.className='result';el.textContent=x.name+' · Expected value '+x.expected+' · With probability −10 pts: '+x.low_probability_expected+' · +10 pts: '+x.high_probability_expected;$('results').append(el)}}catch(e){notice(e.message)}};
(async()=>{await refresh();try{for(const r of await api('history')){bubble('You',r.question);const b=bubble('Aiden',r.answer,JSON.parse(r.sources),[],undefined,r.id);attachArtifacts(b,JSON.parse(r.artifacts||'[]'));if(r.origin==='browser')attachFreshness(b,'browser_unverified')}}catch(e){notice(e.message)}})();
