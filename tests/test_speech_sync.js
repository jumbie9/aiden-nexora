const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const code=fs.readFileSync('static/app.js','utf8');
const source=code.slice(code.indexOf('let voiceGeneration'),code.indexOf('async function send('));
function setup(hasVoice=true,provider="openrouter",voices=[]){
 const nodes=new Map(),bubbles=[],utterances=[];
 function $(id){if(!nodes.has(id))nodes.set(id,{disabled:false,textContent:'',scrollHeight:10,classList:{add(){},remove(){}}});return nodes.get(id)}
 const synth={getVoices:()=>voices,cancel(){},resume(){},addEventListener(){},speak(u){utterances.push(u);u.onstart?.()}};
 const ctx={$,state:{provider},window:hasVoice?{speechSynthesis:synth,SpeechSynthesisUtterance:function(){}}:{},SpeechSynthesisUtterance:function(text){this.text=text},document:{documentElement:{lang:'en'}},setTimeout,clearTimeout,notice(){},bubble(who,text){const b={who,replyText:{nodeValue:text},remove(){b.removed=true}};bubbles.push(b);return b}};
 vm.createContext(ctx);vm.runInContext(source,ctx);return {ctx,bubbles,utterances};
}
let s=setup();s.ctx.spokenReply('Hello world again.');
assert.equal(s.bubbles[0].replyText.nodeValue,'');let u=s.utterances[0];
u.onboundary({name:'word',charIndex:0});assert.equal(s.bubbles[0].replyText.nodeValue,'');
u.onboundary({name:'word',charIndex:6});assert.equal(s.bubbles[0].replyText.nodeValue,'Hello ');
u.onboundary({name:'word',charIndex:12});assert.equal(s.bubbles[0].replyText.nodeValue,'Hello world ');
u.onend();assert.equal(s.bubbles.at(-1).replyText.nodeValue,'Hello world again.');assert.ok(s.bubbles[0].removed);
s=setup();s.ctx.spokenReply('No boundary events.');assert.equal(s.bubbles[0].replyText.nodeValue,'');s.utterances[0].onend();assert.equal(s.bubbles.at(-1).replyText.nodeValue,'No boundary events.');
s=setup();s.ctx.spokenReply('Audio was blocked.');s.utterances[0].onerror();assert.equal(s.bubbles.at(-1).replyText.nodeValue,'Audio was blocked.');
s=setup(false);s.ctx.spokenReply('No speech support.');assert.equal(s.bubbles.at(-1).replyText.nodeValue,'No speech support.');
s=setup();s.ctx.spokenReply('Interrupted answer.');s.ctx.stopVoice();assert.equal(s.bubbles.at(-1).replyText.nodeValue,'Interrupted answer.');
s=setup(true,'native',[{localService:false,lang:'en'}]);s.ctx.spokenReply('Private text');assert.equal(s.utterances.length,0);assert.equal(s.bubbles.at(-1).replyText.nodeValue,'Private text');
s=setup(true,'native',[{localService:true,lang:'en'}]);s.ctx.spokenReply('Local voice');assert.equal(s.utterances.length,1);s.utterances[0].onend();
console.log('PASS: completed-word reveal, chunk completion without boundaries, speech error, no speech support, stop voice.');
