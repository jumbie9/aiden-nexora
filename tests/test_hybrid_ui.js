const assert=require('assert'),vm=require('vm'),fs=require('fs');
const code=fs.readFileSync('static/app.js','utf8');
const source=code.slice(code.indexOf('async function send('),code.indexOf('async function refresh('));
let calls=[],replies=[],allow=true,fail=false;
const elements=new Map();
function $(id){if(!elements.has(id))elements.set(id,{value:'',disabled:false,textContent:'',focus(){}});return elements.get(id)}
const docs=[{name:'Aiden-report.pdf',url:'/api/artifacts/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.pdf'}];
const sandbox={$,busy:false,state:{provider:'openrouter'},stopVoice(){},canSpeak:()=>false,confirm:()=>allow,bubble(){},spokenReply(...x){replies.push(x)},setInterval,clearInterval,api:async(path)=>{calls.push(path);if(path==='chat')return {mode:'workflow',answer:'Oak report',artifacts:docs,image_prompt:'tree',image_backend:{provider:'openrouter',available:true}};if(path==='image'){if(fail)throw Error('provider failure');return {id:'test'}}},waitImageJob:async()=>({url:'/api/images/abc.png'})};
vm.createContext(sandbox);vm.runInContext(source,sandbox);
(async()=>{
 for(const mode of ['success','cancel','failure']){
  calls=[];allow=mode!=='cancel';fail=mode==='failure';$('question').value='Research oak trees and generate an image and create a PDF';await sandbox.send();
  assert.equal(replies.at(-1)[0],'Oak report');assert.equal(replies.at(-1)[9][0].name,'Aiden-report.pdf');
  assert.deepEqual(calls,mode==='cancel'?['chat']:['chat','image']);
  if(mode==='success')assert.equal(replies.at(-1)[3],'/api/images/abc.png');else assert(replies.at(-1)[2].length);
 }
 console.log('PASS: combined response shows answer, image and document link; cancellation/failure preserves other results.');
})().catch(e=>{console.error(e);process.exitCode=1});
