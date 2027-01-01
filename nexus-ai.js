import { CreateMLCEngine } from "https://esm.sh/@mlc-ai/web-llm@0.2.87";

const $ = (id) => document.getElementById(id);
const STORE = "nexus-omega-browser-chat-v1";
const CLOUD_STORE = "nexus-omega-hybrid-session-v1";
const CONVERSATION_KEY = "nexus-omega-hybrid-conversation-v1";
const CONVERSATION_ID = (() => { let id = sessionStorage.getItem(CONVERSATION_KEY); if (!id) { id = (crypto.randomUUID ? crypto.randomUUID() : "nexus-" + Date.now()); sessionStorage.setItem(CONVERSATION_KEY, id); } return id; })();
let engine = null, busy = false, history = [], cloudConfig = {baseUrl:"",accessKey:""}, cloudReady = false;
const systemPrompt = "You are NEXUS Omega, a careful, curious, evidence-aware AI assistant. Explain concepts clearly, distinguish facts from guesses, and state uncertainty. Do not claim consciousness or feelings. Do not invent sources or capabilities. Keep explanations age-appropriate.";

function setState(text,good=false){ $("state").textContent=text; $("dot").classList.toggle("good",good); }
function progress(text,pct){ $("loadText").textContent=text; $("bar").style.width=Math.max(0,Math.min(100,pct*100))+"%"; }
function save(){ try{localStorage.setItem(STORE,JSON.stringify(history.slice(-60)));}catch{} }
function render(){
  const root=$("messages"); root.innerHTML="";
  if(!history.length){root.innerHTML='<div class="empty"><b>Start a conversation.</b>Your messages remain in this browser unless you connect the cloud brain.</div>';return;}
  for(const item of history){const node=document.createElement("div");node.className="msg "+(item.role==="user"?"user":"ai");const who=document.createElement("div");who.className="who";who.textContent=item.role==="user"?"YOU":"NEXUS";const body=document.createElement("div");body.textContent=item.content;node.append(who,body);root.append(node);}
  root.scrollTop=root.scrollHeight;
}
function add(role,content){history.push({role,content});save();render();}
function updateSend(){ $("send").disabled=busy||(!engine&&!cloudReady); }
function loadCloudSession(){
  try{const saved=JSON.parse(sessionStorage.getItem(CLOUD_STORE)||"null");if(saved&&typeof saved.baseUrl==="string"&&typeof saved.accessKey==="string")cloudConfig=saved;}catch{}
  $("cloudUrl").value=cloudConfig.baseUrl||"https://nexus-omega-ojf7.onrender.com";
  $("cloudKey").value=cloudConfig.accessKey||"";
}
async function connectCloud(){
  let baseUrl=$("cloudUrl").value.trim();while(baseUrl.endsWith("/"))baseUrl=baseUrl.slice(0,-1);
  const accessKey=$("cloudKey").value.trim();
  if(!baseUrl.startsWith("https://")||!accessKey){$("cloudState").textContent="Enter a valid HTTPS URL and access key.";return;}
  $("cloudState").textContent="Checking secure connection…";
  try{
    const response=await fetch(baseUrl+"/api/bootstrap",{headers:{"X-Nexus-Key":accessKey},cache:"no-store"});
    if(!response.ok)throw new Error(response.status===401?"Access key rejected.":("Server returned HTTP "+response.status));
    cloudConfig={baseUrl,accessKey};sessionStorage.setItem(CLOUD_STORE,JSON.stringify(cloudConfig));cloudReady=true;
    $("cloudState").textContent="Connected · cloud chat enabled";setState("Hybrid online",true);$("modelName").textContent="LOCAL + CLOUD";updateSend();
  }catch(err){cloudReady=false;$("cloudState").textContent="Connection failed: "+(err.message||String(err));updateSend();}
}
function disconnectCloud(){
  cloudReady=false;cloudConfig={baseUrl:"",accessKey:""};sessionStorage.removeItem(CLOUD_STORE);$("cloudKey").value="";$("cloudState").textContent="Disconnected";$("modelName").textContent=engine?"NEXUS LOCAL ENGINE":"NEXUS ENGINE";setState(engine?"Local AI ready":"Model not loaded",!!engine);updateSend();
}
async function loadModel(){
  if(engine)return;
  if(!("gpu" in navigator)){progress("This browser does not expose WebGPU. The local brain cannot run here.",0);setState(cloudReady?"Cloud ready · local unavailable":"WebGPU unavailable",cloudReady);$("notice").textContent="Local inference requires WebGPU. You can still use the cloud brain after connecting your protected NEXUS server.";return;}
  $("load").disabled=true;setState("Initialising…");
  try{
    const model=$("model").value;
    engine=await CreateMLCEngine(model,{initProgressCallback:(p)=>progress(p.text||"Preparing model…",p.progress||0)});
    progress("Local model loaded.",1);setState(cloudReady?"Hybrid online":"Local AI ready",true);
    $("modelName").textContent=cloudReady?"LOCAL + CLOUD":model;$("unload").disabled=false;updateSend();
  }catch(err){engine=null;setState("Load failed");progress("Could not load model: "+(err?.message||String(err)),0);$("notice").textContent="Local model loading failed. Check WebGPU support and available device memory. The cloud brain can work independently if connected.";}
  finally{$("load").disabled=false;updateSend();}
}
async function cloudReply(message){
  const response=await fetch(cloudConfig.baseUrl+"/api/chat",{method:"POST",headers:{"Content-Type":"application/json","X-Nexus-Key":cloudConfig.accessKey},body:JSON.stringify({conversation_id:CONVERSATION_ID,project_id:"default",message})});
  if(!response.ok)throw new Error(response.status===401?"Cloud access key expired or rejected.":"Cloud chat returned HTTP "+response.status);
  const data=await response.json();if(typeof data.answer!=="string"||!data.answer.trim())throw new Error("Cloud server returned no answer.");return data.answer;
}
async function localReply(){
  const msgs=[{role:"system",content:systemPrompt},...history.slice(-16).map(x=>({role:x.role,content:x.content}))];
  const stream=await engine.chat.completions.create({messages:msgs,temperature:0.65,top_p:0.9,max_tokens:450,stream:true});
  let answer="";
  for await(const chunk of stream){const piece=chunk.choices?.[0]?.delta?.content||"";if(piece){answer+=piece;}}
  return answer;
}
async function sendMessage(text){
  if(busy||!text.trim()||(!engine&&!cloudReady))return;
  busy=true;updateSend();add("user",text.trim());$("prompt").value="";
  const pending={role:"assistant",content:""};let mode="";
  try{
    if(cloudReady){
      try{pending.content=await cloudReply(text.trim());mode="CLOUD";}
      catch(cloudError){
        if(!engine)throw cloudError;
        $("cloudState").textContent="Cloud unavailable · using local fallback";
        pending.content=await localReply();mode="LOCAL FALLBACK";
      }
    }else{pending.content=await localReply();mode="LOCAL";}
    history.push(pending);save();render();setState(mode+" response",true);
  }catch(err){pending.content="NEXUS could not generate a response: "+(err?.message||String(err));history.push(pending);save();render();setState("Response unavailable");}
  finally{busy=false;updateSend();$("prompt").focus();}
}
$("load").addEventListener("click",loadModel);
$("unload").addEventListener("click",async()=>{if(engine){await engine.unload();engine=null;setState(cloudReady?"Cloud AI ready":"Model unloaded",cloudReady);$("send").disabled=!cloudReady;$("unload").disabled=true;progress("Local model unloaded to free device memory.",0);$("modelName").textContent=cloudReady?"CLOUD BRAIN":"NEXUS ENGINE";}});
$("cloudConnect").addEventListener("click",connectCloud);
$("cloudDisconnect").addEventListener("click",disconnectCloud);
$("form").addEventListener("submit",e=>{e.preventDefault();sendMessage($("prompt").value);});
$("prompt").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();$("form").requestSubmit();}});
$("clear").addEventListener("click",()=>{history=[];save();render();});
try{history=JSON.parse(localStorage.getItem(STORE)||"[]");if(!Array.isArray(history))history=[];}catch{history=[];}
loadCloudSession();render();updateSend();
if(cloudConfig.baseUrl && cloudConfig.accessKey){$("cloudUrl").value=cloudConfig.baseUrl;$("cloudKey").value=cloudConfig.accessKey;connectCloud();}
if("serviceWorker" in navigator){navigator.serviceWorker.register("./sw.js").catch(()=>{});}
if(!("gpu" in navigator)){setState("WebGPU unavailable");progress("Connect the cloud brain or use a browser/device with WebGPU for local inference.",0);}
