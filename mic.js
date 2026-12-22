(() => {
const button=document.getElementById('micRecord'),status=document.getElementById('micStatus');
let capture=null;
function wav(samples,rate){
 const n=Math.floor(samples.length*16000/rate),ab=new ArrayBuffer(44+n*2),d=new DataView(ab);
 function str(k,s){for(let i=0;i<s.length;i++)d.setUint8(k+i,s.charCodeAt(i))}
 str(0,'RIFF');d.setUint32(4,36+n*2,true);str(8,'WAVE');str(12,'fmt ');d.setUint32(16,16,true);d.setUint16(20,1,true);d.setUint16(22,1,true);d.setUint32(24,16000,true);d.setUint32(28,32000,true);d.setUint16(32,2,true);d.setUint16(34,16,true);str(36,'data');d.setUint32(40,n*2,true);
 for(let i=0;i<n;i++){const s=Math.max(-1,Math.min(1,samples[Math.floor(i*rate/16000)]||0));d.setInt16(44+i*2,s<0?s*32768:s*32767,true)}
 return ab;
}
async function finish(){
 const c=capture;if(!c)return;capture=null;clearTimeout(c.timer);c.node.disconnect();c.input.disconnect();c.stream.getTracks().forEach(t=>t.stop());await c.ctx.close();button.disabled=true;button.textContent='Record voice';status.textContent='Transcribing locally…';
 try{const a=new Float32Array(c.length);let i=0;for(const x of c.chunks){a.set(x,i);i+=x.length}const r=await fetch('/api/voice/transcribe',{method:'POST',headers:{'X-Nexora-Request':'1','Content-Type':'audio/wav'},body:wav(a,c.rate)});const j=await r.json();if(!r.ok)throw Error(j.detail);document.getElementById('question').value=j.text;status.textContent='Review transcript, then send.'}catch(e){status.textContent=e.message}finally{button.disabled=false}
}
button.onclick=async()=>{
 if(capture){await finish();return}
 button.disabled=true;
 let stream,ctx;
 try{stream=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1}});ctx=new AudioContext();await ctx.resume();const input=ctx.createMediaStreamSource(stream),node=ctx.createScriptProcessor(4096,1,1);const c={stream,ctx,input,node,chunks:[],rate:ctx.sampleRate,length:0};capture=c;
 node.onaudioprocess=e=>{if(capture!==c)return;const x=new Float32Array(e.inputBuffer.getChannelData(0));const max=Math.floor(c.rate*29);const part=x.slice(0,Math.max(0,max-c.length));c.chunks.push(part);c.length+=part.length;if(c.length>=max)finish()};
 input.connect(node);node.connect(ctx.destination);c.timer=setTimeout(finish,29000);button.textContent='Stop recording';status.textContent='Recording locally (up to 29 seconds)…';
 }catch(e){stream?.getTracks().forEach(t=>t.stop());if(ctx)await ctx.close();status.textContent='Microphone unavailable: '+e.message}finally{button.disabled=false}
};
})();
