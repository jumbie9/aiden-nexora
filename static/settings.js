const settingFields={inference_mode:"settingInference",search_policy:'settingSearch',require_current:'settingCurrent',quote_feed:'settingQuote',voice:'settingVoice',reveal:'settingReveal',remember_context:'settingMemory',refresh_weather:'settingWeather'};
let settingReady=false;
function showSettingSection(name){
  for(const b of document.querySelectorAll('[data-settings-section]')){
    const selected=b.dataset.settingsSection===name;b.classList.toggle('selected',selected);b.setAttribute('aria-pressed',String(selected));
  }
  for(const panel of document.querySelectorAll('[data-settings-panel]'))panel.hidden=panel.dataset.settingsPanel!==name;
}
function renderSettingProviders(c){
  const list=$('settingProviders');list.replaceChildren();
  for(const [name,value] of [['AI model',c.provider+' · '+c.model],['Public internet',c.web_available?'Enabled':'Disabled or paused'],['General web search',c.general_search_configured?'Configured':'Brave not configured'],['Image generation',c.image_generation==='none'?'Not configured or offline':c.image_generation],['Stock quotes',c.stock_quotes_configured?'Configured':'Alpha Vantage not configured or web disabled'],['Storage',c.storage+' · '+c.memory_count+' saved notes']]){
    const row=document.createElement('div');row.className='setting-provider';const label=document.createElement('strong');label.textContent=name;const v=document.createElement('span');v.textContent=value;row.append(label,v);list.append(row);
  }
}
async function openSettings(){
  settingReady=false;$('settingsSave').disabled=true;$('settingsStatus').textContent='Loading…';showSettingSection('information');$('settingsDialog').showModal();
  try{
    const data=await api('settings');
    for(const [key,id] of Object.entries(settingFields)){const el=$(id);if(el.type==='checkbox')el.checked=data.preferences[key];else el.value=data.preferences[key]}
    const modes=data.capabilities.runtime.options;for(const option of $("settingInference").options)option.disabled=!modes[option.value]&&option.value!==data.preferences.inference_mode;
    renderSettingProviders(data.capabilities);
    $('settingLearningState').textContent='Discovery '+(data.discovery_enabled?'active':'inactive')+' · language learning '+(data.language_learning_enabled?'active':'inactive')+' · cognitive workspace '+(data.workspace_enabled?'active':'paused')+' · research '+(data.research_paused?'paused':'not paused');
    state.preferences=data.preferences;settingReady=true;$('settingsSave').disabled=false;$('settingsStatus').textContent='';
  }catch(e){$('settingsStatus').textContent=e.message}
}
$('settingsOpen').onclick=openSettings;
$('settingsClose').onclick=()=>$('settingsDialog').close();
$('settingsLab').onclick=()=>{$('settingsDialog').close();view('admin')};
for(const b of document.querySelectorAll('[data-settings-section]'))b.onclick=()=>showSettingSection(b.dataset.settingsSection);
$('settingsSave').onclick=async()=>{
  if(!settingReady)return;
  const p={};for(const [key,id] of Object.entries(settingFields)){const el=$(id);p[key]=el.type==='checkbox'?el.checked:el.value}
  $('settingsSave').disabled=true;$('settingsStatus').textContent='Saving…';
  try{
    const result=await api('settings',p);state.preferences=result.preferences;await refresh();renderSettingProviders(state.capabilities);
    if(!p.voice)stopVoice();$('voiceStatus').textContent=p.voice?'Voice on · automatic replies':'Automatic voice off · press Replay';
    $('settingsStatus').textContent='Settings saved';notice('Settings saved');
  }catch(e){$('settingsStatus').textContent=e.message}
  finally{$('settingsSave').disabled=false}
};
