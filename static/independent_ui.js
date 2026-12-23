(function(){
 const button=$("independentCheck"),status=$("independentStatus"),models=$("independentModels");
 if(!button||!status||!models)return;
 async function refreshIndependent(){
   try{const r=await api("independent/status");status.textContent="Policy: "+r.policy+" · Chat: "+r.chat_provider+" · Images: "+r.image_provider+" · Engine "+(r.engine_configured?"configured":"not configured")+" · Storage: "+r.storage+".";

     models.textContent="Selected chat model: "+r.model+" · Image model: "+r.image_model+"."+(!r.external_ai_enabled?" External AI providers blocked.":" External providers retained for compatibility.");}
   catch(e){status.textContent=e.message;}
 }
 button.onclick=async()=>{button.disabled=true;models.textContent="Checking model catalog…";
   try{const r=await api("independent/test",{},20000);models.textContent=r.message+(r.reachable?" · Models: "+(r.models.join(", ")||"None loaded"):"")+(r.reachable&&!r.selected_available?" · Selected chat model not found.":"")+(r.reachable&&r.image_available===false?" · Selected image model not listed; install it on your engine host.":r.image_available===true?" · Image model listed (generation not yet verified).":"");}
   catch(e){models.textContent=e.message;}
   finally{button.disabled=false;}
 };
 $("settingsOpen").addEventListener("click",refreshIndependent);
})();
