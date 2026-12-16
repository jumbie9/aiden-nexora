async function crawlRefresh(){
 try{
  const s=await api('crawler');
  $('crawlStatus').textContent=(s.enabled?'Running':s.configured?'Paused by global research setting':'Paused')+' · '+s.daily_attempts+'/'+s.daily_limit+' daily attempts · '+(s.counts.learned||0)+' indexed · '+(s.counts.queued||0)+' queued';
  $('crawlRecent').textContent=s.recent.map(x=>x.state+' · '+x.url+' — '+x.detail).join('\n');
  $('crawlEnable').disabled=!s.online||s.configured;$('crawlPause').disabled=!s.configured;
 }catch(e){$('crawlStatus').textContent=e.message}
}
$('crawlEnable').onclick=async()=>{try{await api('crawler/configure',{enabled:true});await crawlRefresh()}catch(e){notice(e.message)}};
$('crawlPause').onclick=async()=>{try{await api('crawler/configure',{enabled:false});await crawlRefresh()}catch(e){notice(e.message)}};
$('crawlAdd').onclick=async()=>{try{const r=await api('crawler/seed',{url:$('crawlSeed').value.trim()});notice(r.added?'Added seed':'Already queued or queue full');await crawlRefresh()}catch(e){notice(e.message)}};
$('crawlReload').onclick=crawlRefresh;
$('lexiconRefresh').onclick=async()=>{try{const l=await api('lexicon');$('lexiconResult').textContent=l.length?l.map(x=>x.symbol+' = '+x.word+' ('+x.records+' records)').join('\n'):'More indexed knowledge is needed.'}catch(e){notice(e.message)}};
const AVATAR_KEY='aether-private-avatar';
function showPortrait(data){const img=$('privatePortrait');if(data&&/^data:image\/jpeg;base64,/.test(data)){img.src=data;img.hidden=false;$('avatar').classList.add('personal')}else{img.hidden=true;img.removeAttribute('src');$('avatar').classList.remove('personal')}}
try{showPortrait(localStorage.getItem(AVATAR_KEY))}catch(e){}
$('avatarFile').onchange=async()=>{
 const f=$('avatarFile').files[0];if(!f)return;
 try{
  if(f.size>15*1024*1024||!['image/png','image/jpeg','image/webp'].includes(f.type))throw Error('Choose a PNG, JPEG or WebP under 15 MB.');
  const bitmap=await createImageBitmap(f);
  const c=document.createElement('canvas');c.width=c.height=512;
  const edge=Math.min(bitmap.width,bitmap.height);
  c.getContext('2d').drawImage(bitmap,(bitmap.width-edge)/2,(bitmap.height-edge)/2,edge,edge,0,0,512,512);bitmap.close();
  const data=c.toDataURL('image/jpeg',.88);localStorage.setItem(AVATAR_KEY,data);showPortrait(data);$('avatarStatus').textContent='Private portrait saved on this browser.';
 }catch(e){$('avatarStatus').textContent=e.message}
};
$('avatarRemove').onclick=()=>{try{localStorage.removeItem(AVATAR_KEY);showPortrait(null);$('avatarStatus').textContent='Portrait removed.'}catch(e){notice(e.message)}};
