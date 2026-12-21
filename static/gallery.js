const $=id=>document.getElementById(id);
let offset=0;const limit=24;
async function load(){
 try{
  const r=await fetch('/api/gallery?offset='+offset+'&limit='+limit);
  if(!r.ok)throw Error('Cannot load image library (HTTP '+r.status+').');
  const data=await r.json();$('galleryCount').textContent=data.total+' images';$('prev').disabled=offset===0;$('next').disabled=offset+limit>=data.total;
  $('gallery').replaceChildren();$('galleryStatus').textContent=data.total?'':'No images yet.';
  for(const x of data.items){
   const card=document.createElement('article');card.className='panel';const img=document.createElement('img');img.src=x.url;img.alt=x.prompt;img.loading='lazy';
   const caption=document.createElement('p');caption.textContent=x.prompt;const open=document.createElement('button');open.type='button';open.textContent='View';open.className='quiet';open.onclick=()=>window.AidenImages.show(x.url,x.prompt,open);
   const download=document.createElement('a');download.href=x.url;download.download=x.id+'.png';download.textContent='Download';download.className='button quiet';
   card.append(window.AidenImages.attach(img),caption,open,download);$('gallery').append(card);
  }
 }catch(e){$('galleryStatus').textContent=e.message}
}
$('prev').onclick=()=>{offset=Math.max(0,offset-limit);load()};$('next').onclick=()=>{offset+=limit;load()};$('reload').onclick=load;
$('uploadForm').onsubmit=async e=>{
 e.preventDefault();const files=[...$('uploadFile').files];if(!files.length)return;
 $('uploadButton').disabled=true;let count=0;const failures=[];
 try{
  for(const f of files){
   $('uploadStatus').textContent='Uploading '+(count+failures.length+1)+' of '+files.length+'…';
   try{
    if(f.size>20*1024*1024)throw Error('Over 20 MiB');
    const r=await fetch('/api/gallery/upload?name='+encodeURIComponent(f.name),{method:'POST',headers:{'X-Nexora-Request':'1','Content-Type':'application/octet-stream'},body:f});
    const j=await r.json();if(!r.ok)throw Error(typeof j.detail==='string'?j.detail:'Upload failed');count++;
   }catch(err){failures.push(f.name+': '+err.message)}
  }
  $('uploadStatus').textContent=count+' uploaded'+(failures.length?'; '+failures.join('; '):'.');$('uploadFile').value='';offset=0;await load();
 }finally{$('uploadButton').disabled=false}
};
load();
