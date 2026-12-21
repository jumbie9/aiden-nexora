/* Shared, same-origin image viewer for private Aiden images. */
window.AidenImages=(()=>{
  const validPath=/^\/api\/images\/[a-f0-9]{32}\.png$/;
  let dialog,view,stage,download,openTab,zoom,copy,share,close,status,dimensions;
  let current=null,requestId=0,origin=null,blobPromise=null,controller=null;
  function element(tag,cls,text){const n=document.createElement(tag);if(cls)n.className=cls;if(text)n.textContent=text;return n}
  function button(text,action,cls='quiet'){const b=element('button',cls,text);b.type='button';b.addEventListener('click',action);return b}
  function pathOf(value){
    try{const u=new URL(value,location.origin);if(u.origin===location.origin&&!u.search&&!u.hash&&validPath.test(u.pathname))return u.pathname}catch{}
    return null;
  }
  function fileName(path){return 'Aiden-'+path.split('/').pop()}
  function downloadLink(path,cls='button quiet'){const a=element('a',cls,'Download PNG');a.href=path+"?download=1";a.download=fileName(path);return a}
  function create(){
    dialog=element('dialog','aiden-image-dialog');dialog.setAttribute('aria-labelledby','aiden-image-title');
    const head=element('div','image-view-head'),heading=element('div','image-view-heading');
    const title=element('h2','','Image preview');title.id='aiden-image-title';
    dimensions=element('small','','Loading image…');heading.append(title,dimensions);
    close=button('Close ×',()=>dialog.close());close.setAttribute('aria-label','Close image viewer');head.append(heading,close);
    stage=element('div','image-view-stage');view=element('img','image-view-full');stage.append(view);
    const foot=element('div','image-view-toolbar');
    download=downloadLink('/');download.className='button';
    zoom=button('Actual size',()=>{const active=stage.classList.toggle('actual-size');zoom.textContent=active?'Fit to window':'Actual size';zoom.setAttribute('aria-pressed',String(active));stage.scrollTop=stage.scrollLeft=0});
    zoom.setAttribute('aria-pressed','false');
    openTab=element('a','button quiet','Open original');openTab.target='_blank';openTab.rel='noopener noreferrer';
    copy=button('Copy image',copyImage);share=button('Share image',shareImage);
    status=element('p','image-view-status');status.setAttribute('role','status');
    foot.append(download,zoom,copy,share,openTab);
    dialog.append(head,stage,foot,status);document.body.append(dialog);
    dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close()});
    dialog.addEventListener('close',()=>{requestId++;controller?.abort();current=null;blobPromise=null;view.removeAttribute('src');origin?.focus();origin=null});
  }
  function imageBlob(path,signal){
    return fetch(path,{credentials:'same-origin',cache:'no-store',signal}).then(r=>{if(!r.ok)throw Error('Image is no longer available.');return r.blob()}).then(b=>{if(b.type!=='image/png'||!b.size)throw Error('Invalid image response.');return b});
  }
  async function copyImage(){
    const token=requestId;if(!blobPromise)return;
    try{await navigator.clipboard.write([new ClipboardItem({'image/png':blobPromise})]);if(token===requestId)status.textContent='Image copied.'}
    catch{if(token===requestId)status.textContent='Copy unavailable. Use Download PNG instead.'}
  }
  async function shareImage(){
    const token=requestId,path=current?.path;if(!path||!current.file)return;
    try{await navigator.share({files:[current.file],title:'Aiden image'});if(token===requestId)status.textContent='Share completed.'}
    catch(e){if(token===requestId&&e.name!=='AbortError')status.textContent='Sharing unavailable. Download the PNG instead.'}
  }
  function show(value,alt,trigger){
    const path=pathOf(value);if(!path)return;
    if(!dialog)create();controller?.abort();controller=new AbortController();
    const token=++requestId;current={path,file:null};origin=trigger;
    status.textContent='';dimensions.textContent='Loading image…';stage.classList.remove('actual-size');zoom.textContent='Actual size';zoom.setAttribute('aria-pressed','false');zoom.disabled=true;copy.disabled=true;share.disabled=true;
    openTab.href=path;download.href=path+"?download=1";download.download=fileName(path);
    view.alt=alt||'Aiden image';
    view.onload=()=>{if(token===requestId){dimensions.textContent=view.naturalWidth+' × '+view.naturalHeight+' pixels · PNG';zoom.disabled=false}};
    view.onerror=()=>{if(token===requestId){dimensions.textContent='Image unavailable';status.textContent='It may have been deleted or lost during a cloud restart.'}};
    view.src=path;copy.hidden=!(navigator.clipboard?.write&&window.ClipboardItem);share.hidden=true;
    // Fetch the original file once, from this authenticated server only, for optional copy/share.
    blobPromise=(!copy.hidden||navigator.share)?imageBlob(path,controller.signal):null;
    if(blobPromise)blobPromise.then(b=>{
      if(token!==requestId)return;
      copy.disabled=copy.hidden;
      if(navigator.share&&navigator.canShare&&window.File){
        const f=new File([b],fileName(path),{type:'image/png'});
        if(navigator.canShare({files:[f]})){current.file=f;share.hidden=false;share.disabled=false}
      }
    }).catch(()=>{if(token===requestId)status.textContent='Copy/share unavailable. Try Download PNG.'});
    if(!dialog.open)dialog.showModal();close.focus();
  }
  function attach(img,includeDownload=false){
    const path=pathOf(img.getAttribute('src'));if(!path)return img;
    const frame=element('div','aiden-image-frame');
    const trigger=button('',()=>show(path,img.alt,trigger),'aiden-image-trigger');
    trigger.setAttribute('aria-label','Open image preview');trigger.setAttribute('aria-haspopup','dialog');trigger.append(img);frame.append(trigger);
    if(includeDownload){const row=element('div','image-inline-actions');row.append(downloadLink(path));frame.append(row)}
    return frame;
  }
  return {attach,show};
})();
