const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const code=fs.readFileSync('static/weather_ui.js','utf8');
const methods=['fillRect','drawImage','beginPath','moveTo','lineTo','stroke','roundRect','fill'];
const markers=[],tileURLs=[];
const ctx={fillText(text,x,y){markers.push({text,x,y})}};
for(const fn of methods)ctx[fn]=()=>{};
const box={getContext:()=>ctx};
class Img{set src(v){tileURLs.push(v);this.onload?.()}}
const env={Image:Img,console,Math,Number,Symbol};
vm.createContext(env);
vm.runInContext(code.slice(0,code.indexOf('function createWeather')),env);
const pts=[];for(const a of [-1,0,1])for(const b of [-1,0,1])pts.push({lat:35.4+a*.5,lon:-80.58+b*.65,temperature:50+a+b,precipitation:.02});
const data={location:{lat:35.4,lon:-80.58},points:pts};
env.drawWeatherMap(box,data,'temp');
assert.ok(markers.some(x=>x.text==='50°F'));assert.ok(tileURLs.every(x=>x.startsWith('https://tile.openstreetmap.org/')));
assert.ok(markers.every(x=>Number.isFinite(x.x)&&Number.isFinite(x.y)));assert.ok(tileURLs.length>0);
markers.length=0;env.drawWeatherMap(box,data,'rain');assert.ok(markers.some(x=>x.text==='0.02 in'));
console.log('PASS: simulated weather canvas — geographic projection, temperature/precipitation markers, approved basemap origin.');
