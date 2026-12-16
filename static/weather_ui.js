/* Weather card: direct provider readings over an OpenStreetMap basemap. No external JS. */
const wxFmt=(v,unit='',digits=0)=>typeof v==='number'&&Number.isFinite(v)?v.toFixed(digits)+unit:'—';
let activeWeather=null;
function wxEl(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e}
function wxLink(text,url){const a=wxEl('a',text);a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a}
function mapWorld(lat,lon,z){
 const n=256*2**z;const r=Math.max(-85.0511,Math.min(85.0511,lat))*Math.PI/180;
 return [(lon+180)/360*n,(1-Math.asinh(Math.tan(r))/Math.PI)/2*n];
}
function wrapDelta(x,n){return ((x+n/2)%n+n)%n-n/2}
function drawWeatherMap(canvas,data,mode){
 const W=canvas.width=680,H=canvas.height=420,ctx=canvas.getContext('2d');
 if(!ctx)return;
 const center=data.location; const base=mapWorld(center.lat,center.lon,0);
 let maxX=0,maxY=0;
 for(const p of data.points){const [x,y]=mapWorld(p.lat,p.lon,0);maxX=Math.max(maxX,Math.abs(wrapDelta(x-base[0],256)));maxY=Math.max(maxY,Math.abs(y-base[1]))}
 const z=Math.max(2,Math.min(10,Math.floor(Math.log2(Math.min((W-120)/Math.max(.01,maxX*2),(H-100)/Math.max(.01,maxY*2))))));
 const n=256*2**z, [cx,cy]=mapWorld(center.lat,center.lon,z);
 const ox=cx-W/2,oy=cy-H/2,token=Symbol();canvas._wxToken=token;
 const tiles=[];const total=2**z;
 function draw(){
  if(canvas._wxToken!==token)return;
  ctx.fillStyle='#142635';ctx.fillRect(0,0,W,H);
  // Draw tiles first, then data markers at actual projected coordinates, even if map tiles are unavailable.
  for(const t of tiles)if(t.loaded){ctx.drawImage(t.img,t.x,t.y,256,256)}
  if(!tiles.some(t=>t.loaded)){ctx.strokeStyle='#304c5a';for(let x=0;x<W;x+=64){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,H);ctx.stroke()}for(let y=0;y<H;y+=64){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(W,y);ctx.stroke()}}
  for(let i=data.points.length-1;i>=0;i--){
   const p=data.points[i], [px,py]=mapWorld(p.lat,p.lon,z);
   const x=W/2+wrapDelta(px-cx,n),y=py-oy;
   const probability=data.precipitation_mode==='probability';const value=mode==='rain'?(probability?p.rain_chance:p.precipitation):p.temperature;
   const label=mode==='rain'?(probability?wxFmt(value,'%'):wxFmt(value,' in',2)):wxFmt(value,'°F');
   const hue=mode==='rain'?(value===null?215:value>0?205:155):Math.max(0,Math.min(235,235-(Number(value)-5)*2.5));
   ctx.beginPath();ctx.roundRect(x-36,y-18,72,36,8);
   ctx.fillStyle=value===null?'#364454':'hsl('+hue+' 67% 25%)';ctx.fill();
   ctx.lineWidth=i===0?3:1;ctx.strokeStyle=i===0?'#e6fff9':'#ffffffb0';ctx.stroke();
   ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='bold 14px system-ui';ctx.fillStyle='#fff';ctx.fillText(label,x,y);
  }
 }
 for(let ty=Math.floor(oy/256);ty<=Math.floor((oy+H)/256);ty++)for(let tx=Math.floor(ox/256);tx<=Math.floor((ox+W)/256);tx++){
  if(ty<0||ty>=total)continue;
  const img=new Image(),t={img,x:tx*256-ox,y:ty*256-oy,loaded:false};tiles.push(t);
  img.referrerPolicy='strict-origin-when-cross-origin';img.onload=()=>{t.loaded=true;draw()};
  img.src='https://tile.openstreetmap.org/'+z+'/'+((tx%total+total)%total)+'/'+ty+'.png';
 }
 draw()
}
function createWeather(container,data,query){
 let current=data,mode='temp',loading=false,card=wxEl('div',undefined,'wx-card');
 const top=wxEl('div',undefined,'wx-top');const title=wxEl('div');const actions=wxEl('div',undefined,'wx-actions');
 const refresh=wxEl('button','Refresh weather','quiet');refresh.type='button';
 const status=wxEl('p',undefined,'wx-status');status.setAttribute('role','status');
 const stats=wxEl('div',undefined,'wx-stats'), forecast=wxEl('div',undefined,'wx-days');
 const mapWrap=wxEl('div',undefined,'wx-map-wrap'),mapHead=wxEl('div',undefined,'wx-top');
 const temp=wxEl('button','Temperature','quiet'),rain=wxEl('button','Precipitation','quiet');temp.type=rain.type='button';
 const canvas=wxEl('canvas');canvas.setAttribute('role','img');canvas.setAttribute('aria-label','Weather data map');
 const legend=wxEl('p',undefined,'wx-legend'),credits=wxEl('div',undefined,'wx-credits');
 credits.append(wxLink('© OpenStreetMap contributors','https://www.openstreetmap.org/copyright'),document.createTextNode(' · '),wxEl('span','Weather provider'),document.createTextNode(' · '),wxLink('Report map issue','https://www.openstreetmap.org/fixthemap'));
 const radar=wxEl('div',undefined,'wx-credits');
 const heading=wxEl('h3','Regional weather map');const btns=wxEl('div',undefined,'wx-actions');btns.append(temp,rain);mapHead.append(heading,btns);
 mapWrap.append(mapHead,canvas,legend,credits,radar);
 actions.append(refresh);top.append(title,actions);card.append(top,status,stats,mapWrap,wxEl('h3','7-day forecast'),forecast);container.append(card);
 function render(){
  const c=current.current,p=current.location;
  title.replaceChildren(wxEl('h2',p.name),wxEl('p',c.condition+' · '+(current.data_kind||'Current model estimate')));
  status.textContent=current.source+' · Data time '+c.time.replace('T',' ')+' · '+p.timezone+' | Retrieved '+new Date(current.fetched_at).toLocaleString()+(current.diagnostics?.length?' | Alternate lookup used: '+current.diagnostics.join(' '):'');
  stats.replaceChildren();
  for(const [name,value] of [['Temperature',wxFmt(c.temperature,'°F')],['Feels like',wxFmt(c.feels_like,'°F')],['Humidity',wxFmt(c.humidity,'%')],['Wind',wxFmt(c.wind,' mph')],[current.precipitation_mode==='probability'?'Rain chance':'Precipitation',current.precipitation_mode==='probability'?wxFmt(c.rain_chance,'%'):wxFmt(c.precipitation,' in',2)]]){
   const el=wxEl('div',undefined,'wx-stat');el.append(wxEl('small',name),wxEl('strong',value));stats.append(el)
  }
  forecast.replaceChildren();for(const day of current.daily){const el=wxEl('div',undefined,'wx-day');el.append(wxEl('strong',day.date),wxEl('span',day.condition),wxEl('span',wxFmt(day.high,'°')+' / '+wxFmt(day.low,'°')+' F'),wxEl('small','Precip. chance '+wxFmt(day.rain_chance,'%')));forecast.append(el)}
  temp.classList.toggle('wx-selected',mode==='temp');rain.classList.toggle('wx-selected',mode==='rain');
  const interval=c.interval_seconds;rain.textContent=current.precipitation_mode==='probability'?'Rain chance':'Precipitation';
  legend.textContent=(mode==='temp'?'Temperature (°F)':current.precipitation_mode==='probability'?'Chance of precipitation (%)':('Precipitation (inches'+(interval?' per '+Math.round(interval/60)+' min':' per model interval')+')'))+' · '+current.map_type;
  credits.replaceChildren(wxLink('© OpenStreetMap contributors','https://www.openstreetmap.org/copyright'),document.createTextNode(' · '),wxLink(current.source,current.source?.startsWith('NOAA')?'https://www.weather.gov/':'https://open-meteo.com/'),document.createTextNode(' · '),wxLink('Report map issue','https://www.openstreetmap.org/fixthemap'));radar.replaceChildren();if(p.country_code==='US')radar.append(wxLink('Open official NOAA / NWS live radar','https://radar.weather.gov/'));
  drawWeatherMap(canvas,current,mode)
 }
 async function reload(){
  if(loading)return;loading=true;refresh.disabled=true;status.textContent='Refreshing latest data…';
  try{current=await api('weather',{location:query},65000);render()}
  catch(e){status.textContent='Refresh failed: '+e.message+' Showing previous data from '+current.current.time.replace('T',' ')+'.'}
  finally{loading=false;refresh.disabled=false}
 }
 refresh.onclick=reload;temp.onclick=()=>{mode='temp';render()};rain.onclick=()=>{mode='rain';render()};
 render();activeWeather={card,reload};return card;
}
function attachWeather(data,query){const target=$('messages').lastElementChild;if(target)createWeather(target,data,query);$('messages').scrollTop=$('messages').scrollHeight}
$('weatherForm').onsubmit=async e=>{
 e.preventDefault();const q=$('weatherLocation').value.trim();if(!q)return;
 $('weatherSubmit').disabled=true;$('weatherStatus').textContent='Getting live weather…';
 try{const data=await api('weather',{location:q},65000);$('weatherPanel').replaceChildren();createWeather($('weatherPanel'),data,q);$('weatherStatus').textContent=''}
 catch(e){$('weatherStatus').textContent=e.message}
 finally{$('weatherSubmit').disabled=false}
};
setInterval(()=>{if(!document.hidden&&activeWeather?.card.isConnected&&activeWeather.card.getClientRects().length)activeWeather.reload()},600000);
