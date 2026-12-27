import { CreateMLCEngine } from "https://esm.sh/@mlc-ai/web-llm@0.2.87";

const $ = (id) => document.getElementById(id);
const MODEL_LABEL = "NEXUS · Qwen2.5 0.5B (local)";
const STORE = "nexus-omega-browser-chat-v1";
let engine = null;
let busy = false;
let history = [];
const systemPrompt = "You are NEXUS Omega, a careful, curious, evidence-aware AI assistant. Explain concepts clearly, reason step by step internally, and give concise useful answers. Distinguish facts from guesses. If uncertain, say so. Do not claim to be conscious or to have feelings. Do not invent sources, live access, or capabilities. The user is a school student, so keep explanations age-appropriate and supportive.";

function setState(text, good=false){ $("state").textContent=text; $("dot").classList.toggle("good",good); }
function progress(text,pct){ $("loadText").textContent=text; $("bar").style.width=Math.max(0,Math.min(100,pct*100))+"%"; }
function save(){ try{localStorage.setItem(STORE,JSON.stringify(history.slice(-60)));}catch{} }
function render(){
  const root=$("messages"); root.innerHTML="";
  if(!history.length){root.innerHTML='<div class="empty"><b>Start a conversation.</b>Your messages remain in this browser. Nothing is sent to a NEXUS server.</div>';return;}
  for(const item of history){
    const node=document.createElement("div"); node.className="msg "+(item.role==="user"?"user":"ai");
    const who=document.createElement("div"); who.className="who"; who.textContent=item.role==="user"?"YOU":"NEXUS";
    const body=document.createElement("div"); body.textContent=item.content;
    node.append(who,body); root.append(node);
  }
  root.scrollTop=root.scrollHeight;
}
function add(role,content){history.push({role,content});save();render();}
async function loadModel(){
  if(engine)return;
  if(!("gpu" in navigator)){progress("This browser does not expose WebGPU. NEXUS local inference cannot run here.",0);setState("WebGPU unavailable");$("notice").textContent="This device/browser does not expose WebGPU. No cloud fallback or paid API is being used. Try a supported desktop Chrome/Edge browser or a device with WebGPU.";return;}
  $("load").disabled=true; setState("Initialising…");
  try{
    const model=$("model").value;
    engine=await CreateMLCEngine(model,{initProgressCallback:(p)=>{progress(p.text||"Preparing model…",p.progress||0);}});
    progress("Model loaded. Ready for private local chat.",1); setState("AI ready",true);
    $("modelName").textContent=model; $("send").disabled=false; $("unload").disabled=false;
  }catch(err){
    engine=null; setState("Load failed"); progress("Could not load model: "+(err?.message||String(err)),0);
    $("notice").textContent="Model loading failed. This usually means WebGPU support or available GPU memory is insufficient. No remote API fallback was used.";
  }finally{$("load").disabled=false;}
}
async function sendMessage(text){
  if(!engine||busy||!text.trim())return;
  busy=true;$("send").disabled=true;
  add("user",text.trim()); $("prompt").value="";
  const pending={role:"assistant",content:""};
  try{
    const msgs=[{role:"system",content:systemPrompt},...history.slice(-16).map(x=>({role:x.role,content:x.content}))];
    const stream=await engine.chat.completions.create({messages:msgs,temperature:0.65,top_p:0.9,max_tokens:450,stream:true});
    const node=document.createElement("div");node.className="msg ai";
    const who=document.createElement("div");who.className="who";who.textContent="NEXUS";
    const body=document.createElement("div");body.textContent="";node.append(who,body);$("messages").append(node);
    for await(const chunk of stream){const piece=chunk.choices?.[0]?.delta?.content||"";if(piece){pending.content+=piece;body.textContent=pending.content;$("messages").scrollTop=$("messages").scrollHeight;}}
    history.push(pending);save();
  }catch(err){add("assistant","Generation failed: "+(err?.message||String(err)));}
  finally{busy=false;$("send").disabled=!engine;$("prompt").focus();}
}
$("load").addEventListener("click",loadModel);
$("unload").addEventListener("click",async()=>{if(engine){await engine.unload();engine=null;setState("Model unloaded");$("send").disabled=true;$("unload").disabled=true;progress("Model unloaded to free device memory.",0);}});
$("form").addEventListener("submit",e=>{e.preventDefault();sendMessage($("prompt").value);});
$("prompt").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();$("form").requestSubmit();}});
$("clear").addEventListener("click",()=>{history=[];save();render();});
try{history=JSON.parse(localStorage.getItem(STORE)||"[]");if(!Array.isArray(history))history=[];}catch{history=[];}
render();
if ("serviceWorker" in navigator) { navigator.serviceWorker.register("./sw.js").catch(() => {}); }
if(!("gpu" in navigator)){setState("WebGPU unavailable");progress("This browser does not support WebGPU. Try another supported browser/device.",0);}
