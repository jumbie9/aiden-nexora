const assert=require('node:assert/strict'), fs=require('node:fs'), vm=require('node:vm');
const app=fs.readFileSync('static/app.js','utf8');
const source=app.slice(app.indexOf('let voiceGeneration'),app.indexOf("$('chatForm').onsubmit"));
const elements=new Map(), spoken=[], bubbles=[], messages=[];
function $(id){if(!elements.has(id))elements.set(id,{value:'',disabled:false,textContent:'',focus(){},classList:{add(){},remove(){}}});return elements.get(id)}
let providerFailure=false;
const synth={getVoices:()=>[],cancel(){},resume(){},addEventListener(){},speak(u){spoken.push(u.text);u.onstart?.();u.onend?.()}};
const sandbox={$,window:{speechSynthesis:synth,SpeechSynthesisUtterance:function(){}},SpeechSynthesisUtterance:function(text){this.text=text},document:{documentElement:{lang:'en'}},busy:false,state:{provider:'openrouter'},setInterval,clearInterval,setTimeout,clearTimeout,notice(s){messages.push(s)},bubble(...args){bubbles.push(args)},api:async()=>{if(providerFailure)throw Error('OpenRouter is rate limited.');return {answer:'Hello! How can I help?',sources:[],research_errors:[]}}};
vm.createContext(sandbox);vm.runInContext(source,sandbox);
(async()=>{
  $('question').value='hello';await sandbox.send();
  assert.equal(bubbles.at(-1)[1],'Hello! How can I help?');
  assert.equal(spoken.at(-1),'Hello! How can I help?');
  assert.equal($('send').disabled,false);
  $('replayVoice').onclick();assert.equal(spoken.filter(x=>x==='Hello! How can I help?').length,2);
  $('testVoice').onclick();assert.equal(spoken.at(-1),'Hello! My voice is ready.');
  providerFailure=true;$('question').value='Explain gravity';await sandbox.send();
  assert.equal(bubbles.at(-1)[1],'OpenRouter is rate limited.');
  assert.equal(spoken.at(-1),'OpenRouter is rate limited.');
  assert.equal($('question').value,'Explain gravity');assert.equal($('send').disabled,false);
  console.log('PASS: simulated DOM/speech test — auto speech, replay, test voice, error speech, retry restored.');
})().catch(e=>{console.error(e);process.exitCode=1});
