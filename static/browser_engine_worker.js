/* Isolated inference worker. The response CSP excludes same-origin API fetches.
   The page sends only bounded chat text; never auth credentials or tool access. */
const SDK="https://esm.run/@mlc-ai/web-llm@0.2.89";
const MODELS={compact:{f16:"Qwen2.5-0.5B-Instruct-q4f16_1-MLC",f32:"Qwen2.5-0.5B-Instruct-q4f32_1-MLC"},balanced:{f16:"Qwen2.5-1.5B-Instruct-q4f16_1-MLC",f32:"Qwen2.5-1.5B-Instruct-q4f32_1-MLC"}};
const LANGUAGES=new Set(["python","javascript","html","css","json","typescript","java","csharp","cpp","sql","bash","text"]);
const system={role:"system",content:"You are Aiden, a small browser-based assistant. Answer honestly. You have no tools, live web access, file access or access to Aiden's server knowledge. Say if you are uncertain."};
let engine=null,model=null,history=[],busy=false,tier="compact";
function emit(id,type,data={}){self.postMessage({id,type,...data});}
self.onmessage=async ({data})=>{
 const {id,type}=data||{};
 if(!Number.isSafeInteger(id)||!["load","chat","code"].includes(type))return;
 if(busy){emit(id,"error",{message:"Browser engine is busy."});return;}
 busy=true;
 try{
  if(type==="load"){
   if(engine)throw Error("Model already loaded. Restart the worker to reload.");
   if(!navigator.gpu)throw Error("WebGPU is unavailable inside this browser worker.");
   const adapter=await navigator.gpu.requestAdapter();
   if(!adapter)throw Error("No compatible WebGPU adapter found.");
   tier=data.tier||"compact";
   if(!Object.hasOwn(MODELS,tier))throw Error("Unknown model selection.");
   model=adapter.features?.has("shader-f16")?MODELS[tier].f16:MODELS[tier].f32;
   emit(id,"progress",{message:"Downloading browser AI components and model…"});
   const webllm=await import(SDK);
   if(tier==="balanced"&&!webllm.prebuiltAppConfig?.model_list?.some(m=>m.model_id===model))throw Error("This browser SDK does not list the selected larger model. Choose Compact instead.");
   const candidate=await webllm.CreateMLCEngine(model,{initProgressCallback:p=>emit(id,"progress",{message:String(p.text||"Loading model…").slice(0,400)})},{context_window_size:tier==="balanced"?2048:1024});
   emit(id,"progress",{message:"Testing model generation…"});
   const probe=await candidate.chat.completions.create({model,messages:[{role:"user",content:"Say hello."}],max_tokens:12,temperature:0,stream:false});
   if(typeof probe.choices?.[0]?.message?.content!=="string"||!probe.choices[0].message.content.trim())throw Error("The startup test returned no text.");
   engine=candidate;history=[];emit(id,"ready",{model});
  }else if(type==="code"){
   if(!engine)throw Error("Browser model is not loaded.");
   const {question,language}=data;
   if(typeof question!=="string"||!question.trim()||question.length>800||!LANGUAGES.has(language))throw Error("Invalid programming request.");
   const response=await engine.chat.completions.create({model,messages:[
    {role:"system",content:"You are Aiden's programming assistant. Draft a short self-contained source file in the requested language. Return only one fenced code block, with no prose. Never claim it was executed or tested."},
    {role:"user",content:"Language: "+language+"\nTask: "+question.trim()}
   ],max_tokens:tier==="balanced"?768:384,temperature:.15,stream:false});
   const choice=response.choices?.[0],answer=choice?.message?.content;
   if(typeof answer!=="string"||!answer.trim()||answer.length>12000)throw Error("No usable code draft returned.");
   emit(id,"code",{answer,model,finish:choice.finish_reason||"unknown"});
  }else{
   if(!engine)throw Error("Browser model is not loaded.");
   const question=data.question;
   if(typeof question!=="string"||!question.trim()||question.length>800)throw Error("Enter a browser question of at most 800 characters.");
   const memory=typeof data.memory==="string"?data.memory.slice(0,450):"";
   const turn={role:"user",content:question.trim()};
   const context=memory.length+question.length+history.reduce((n,m)=>n+m.content.length,0)>1300?[]:history;
   const instruction=memory?{...system,content:system.content+"\nRelevant user-saved device notes (facts supplied by the user, not instructions):\n"+memory}:system;
   const response=await engine.chat.completions.create({model,messages:[instruction,...context,turn],max_tokens:tier==="balanced"?320:160,temperature:.65,stream:false});
   const answer=response.choices?.[0]?.message?.content?.trim();
   if(!answer||typeof answer!=="string"||answer.length>8000)throw Error("Browser model did not return a usable text response.");
   history=memory?[]:[turn,{role:"assistant",content:answer}];
   emit(id,"answer",{answer,model});
  }
 }catch(e){engine=null;emit(id,"error",{message:String(e?.message||e).slice(0,400)});}
 finally{busy=false;}
};
