const $ = s => document.querySelector(s);
let state = null;
let nexusKey = sessionStorage.getItem("nexus_access_key") || "";
const api = async (url, opts={}) => {
  const headers = {...(opts.headers||{}), "X-Nexus-Key":nexusKey};
  if (!(opts.body instanceof FormData) && !headers["Content-Type"]) headers["Content-Type"]="application/json";
  const r = await fetch(url,{...opts,headers});
  if(!r.ok) throw new Error((await r.text()).slice(0,300));
  return r.json();
};
async function unlockWorkspace(key){
  const r=await fetch("/api/bootstrap",{headers:{"X-Nexus-Key":key}});
  if(!r.ok) throw new Error(r.status===401?"That access key is incorrect.":(await r.text()).slice(0,200));
  nexusKey=key;sessionStorage.setItem("nexus_access_key",key);
  $("#loginOverlay").hidden=true;
  state=await r.json();
  renderMessages(state.messages);renderRuns(state.runs);renderConcepts();renderMemory(state.memories);renderSelf(state.self_model);renderEvents(state.events);renderConsciousness();renderDocuments(state.documents||[]);
}
function esc(s=""){return String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
function show(view){
  document.querySelectorAll(".view").forEach(x=>x.classList.remove("active"));
  $("#view-"+view).classList.add("active");
  document.querySelectorAll(".nav").forEach(x=>x.classList.toggle("active",x.dataset.view===view));
  const names={chat:"Command center",research:"Deep research",knowledge:"Knowledge universe",memory:"Memory & files",self:"Self-model lab",activity:"System activity"};
  $("#viewTitle").textContent=names[view];
  $("#heading").innerHTML=({chat:'A research partner that<br><em>connects the dots.</em>',research:'Go beyond a quick search.<br><em>Build an evidence trail.</em>',knowledge:'Ideas become powerful<br><em>when connected.</em>',memory:'A workspace that<br><em>remembers its work.</em>',self:'Know the system.<br><em>Know its limits.</em>',activity:'Every step visible.<br><em>Progress recoverable.</em>'})[view];
  $("#subheading").textContent=({chat:"Ask questions, explore evidence and build a knowledge system that persists.",research:"Search public scholarly records and create source-linked reports.",knowledge:"Build explicit cross-domain connections with evidence and confidence.",memory:"Save durable project context across sessions and restarts.",self:"A transparent functional self-model, persistent state and measured reflection.",activity:"Inspect events, research runs and saved checkpoints."})[view];
}
document.querySelectorAll(".nav").forEach(b=>b.addEventListener("click",()=>show(b.dataset.view)));
function renderMessages(rows){$("#messages").innerHTML=rows.map(m=>`<div class="msg ${esc(m.role)}">${esc(m.content)}</div>`).join("");$("#messages").scrollTop=$("#messages").scrollHeight;}
function renderRuns(rows){$("#runs").innerHTML=rows.length?rows.map(r=>`<div class="item"><b>${esc(r.objective)}</b><small>${esc(r.status)} · ${r.completed_cycles}/${r.max_cycles} cycles · ${new Date(r.created_at).toLocaleString()}</small><a href="/api/export/${r.id}">Download report (.md)</a></div>`).join(""):'<p>No research runs yet.</p>';}
function renderConcepts(){
 const nodes=state.concepts||[], edges=state.edges||[];
 if(!nodes.length){$("#graph").innerHTML='<p class="graph-empty">Add concepts and connect them to see your knowledge map.</p>';}
 else {
  const width=760, height=Math.max(210,Math.ceil(nodes.length/4)*115+45), positions={};
  nodes.forEach((n,i)=>{const col=i%4,row=Math.floor(i/4);positions[n.id]={x:95+col*190,y:55+row*105};});
  const byId=Object.fromEntries(nodes.map(n=>[n.id,n.label]));
  const lines=edges.map(e=>{const a=positions[e.source_id],b=positions[e.target_id];if(!a||!b)return '';const mx=(a.x+b.x)/2,my=(a.y+b.y)/2-10;return `<line class="edge-line" x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}"/><text class="edge-label" x="${mx}" y="${my}" text-anchor="middle">${esc(e.relation)}</text>`;}).join('');
  const circles=nodes.map(n=>{const p=positions[n.id],label=String(n.label);const short=label.length>21?label.slice(0,19)+'…':label;return `<g><title>${esc(label)} · ${esc(n.domain)} · confidence ${n.confidence}</title><circle class="graph-node" cx="${p.x}" cy="${p.y}" r="37"/><text class="graph-node-text" x="${p.x}" y="${p.y+4}" text-anchor="middle">${esc(short)}</text></g>`;}).join('');
  $("#graph").innerHTML=`<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Concept relationship graph">${lines}${circles}</svg>`;
 }
 $("#conceptList").innerHTML=nodes.map(n=>`<div class="item"><b>${esc(n.label)}</b><small>${esc(n.domain)} · confidence ${n.confidence}</small><p>${esc(n.summary||"No summary")}</p></div>`).join("");
 const options='<option value="">Choose concept…</option>'+nodes.map(n=>`<option value="${esc(n.id)}">${esc(n.label)}</option>`).join("");
 $("#edgeSource").innerHTML=options;$("#edgeTarget").innerHTML=options;
 const byId=Object.fromEntries(nodes.map(n=>[n.id,n.label]));
 $("#edgeList").innerHTML=edges.length?'<div class="item"><b>Relationships</b></div>'+edges.map(e=>`<div class="item"><b>${esc(byId[e.source_id]||'Concept')} → ${esc(byId[e.target_id]||'Concept')}</b><small>${esc(e.relation)} · confidence ${e.confidence}</small><p>${esc(e.evidence||'No evidence note supplied')}</p></div>`).join(""):'<p>No relationships yet. Connect two concepts above.</p>';
}
function renderMemory(rows){$("#memories").innerHTML=rows.length?rows.map(m=>`<div class="item"><b>${esc(m.kind)}</b><small>${new Date(m.created_at).toLocaleString()}</small><p>${esc(m.content)}</p></div>`).join(""):'<p>No saved memories yet.</p>';}
function renderSelf(m){
 $("#selfCards").innerHTML=`<div class="stat"><strong>${m.metrics.runs_total}</strong><span>Research runs recorded</span></div><div class="stat"><strong>${m.metrics.runs_completed}</strong><span>Completed runs</span></div><div class="stat"><strong>${(state.concepts||[]).length}</strong><span>Connected concepts</span></div>`;
 $("#selfDetails").innerHTML=`<div class="continuity"><div><b>Current focus</b><span>${esc(m.focus)}</span></div><div><b>Confidence note</b><span>${esc(m.confidence_note)}</span></div><div><b>Capabilities</b><span>${m.capabilities.map(esc).join(" · ")}</span></div><div><b>Limitations</b><span>${m.limitations.map(esc).join(" · ")}</span></div></div>`;
}
function renderEvents(rows){$("#events").innerHTML=rows.length?rows.map(e=>`<div class="item"><b>${esc(e.event)}</b><small>${new Date(e.created_at).toLocaleString()}</small><p>${esc(e.detail)}</p></div>`).join(""):'<p>No events recorded yet.</p>';}
async function refresh(){
 state=await api("/api/bootstrap");
 renderMessages(state.messages);renderRuns(state.runs);renderConcepts();renderMemory(state.memories);renderSelf(state.self_model);renderEvents(state.events);renderConsciousness();renderDocuments(state.documents||[]);
}
$("#chatForm").addEventListener("submit",async e=>{
 e.preventDefault();const message=$("#chatInput").value.trim();if(!message)return;
 const temp=[...state.messages,{role:"user",content:message}];renderMessages(temp);$("#chatInput").value="";
 try{const out=await api("/api/chat",{method:"POST",body:JSON.stringify({message})});state.messages.push({role:"user",content:message},{role:"assistant",content:out.answer});renderMessages(state.messages);}
 catch(err){alert("Could not send message: "+err.message);}
});
$("#chatInput").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();$("#chatForm").requestSubmit();}});
$("#researchForm").addEventListener("submit",async e=>{
 e.preventDefault();const objective=$("#researchInput").value.trim();if(!objective)return;
 $("#researchResult").innerHTML='<div class="item">Searching Crossref, OpenAlex and arXiv…</div>';
 try{
  const out=await api("/api/research",{method:"POST",body:JSON.stringify({objective,max_cycles:Number($("#cycles").value)})});
  $("#researchResult").innerHTML=`<div class="item"><b>Research scan ${esc(out.status)}</b><small>${out.sources.length} unique source records · ${out.completed_cycles} retrieval cycles</small><a href="/api/export/${out.id}">Download full report (.md)</a></div>`+out.sources.map(s=>`<div class="item"><b>${esc(s.title)}</b><small>${esc(s.provider)} · ${esc(s.published)}</small><p>${esc(s.abstract||"No abstract provided")}</p><a href="${esc(s.url)}" target="_blank" rel="noopener">Open original source ↗</a></div>`).join("");
  await refresh();
 }catch(err){$("#researchResult").innerHTML=`<div class="item">Research error: ${esc(err.message)}</div>`;}
});
$("#conceptForm").addEventListener("submit",async e=>{
 e.preventDefault();const label=$("#conceptLabel").value.trim();if(!label)return;
 await api("/api/concepts",{method:"POST",body:JSON.stringify({label,domain:$("#conceptDomain").value||"Unclassified",summary:$("#conceptSummary").value})});
 $("#conceptForm").reset();await refresh();
});

$("#edgeForm").addEventListener("submit",async e=>{
 e.preventDefault();const source_id=$("#edgeSource").value,target_id=$("#edgeTarget").value;
 if(!source_id||!target_id||source_id===target_id){alert("Choose two different concepts.");return;}
 try{await api("/api/edges",{method:"POST",body:JSON.stringify({source_id,target_id,relation:$("#edgeRelation").value.trim()||"related_to",evidence:$("#edgeEvidence").value.trim(),confidence:0.6})});$("#edgeEvidence").value="";await refresh();}
 catch(err){alert("Could not connect concepts: "+err.message);}
});

$("#memoryForm").addEventListener("submit",async e=>{
 e.preventDefault();const content=$("#memoryInput").value.trim();if(!content)return;
 await api("/api/memory",{method:"POST",body:JSON.stringify({content})});$("#memoryForm").reset();await refresh();
});
async function checkpoint(){const r=await api("/api/checkpoint",{method:"POST",body:"{}"});alert("Checkpoint saved at "+r.checkpoint.created_at);await refresh();}
$("#checkpointBtn").addEventListener("click",checkpoint);$("#saveCheckpoint").addEventListener("click",checkpoint);
$("#reflectBtn").addEventListener("click",async()=>{$("#reflection").textContent=(await api("/api/self-model/reflection",{method:"POST",body:"{}"})).reflection;await refresh();});
(async()=>{try{await refresh();const h=await api("/api/health");$("#health").textContent="Database connected";if(h.ollama_configured)$("#modelPill").textContent="MODEL: "+h.model;}catch(e){$("#health").textContent="Backend connection issue";console.error(e);}})();

function renderConsciousness(){
 const obs=state.self_observations||[], exps=state.consciousness_experiments||[];
 $("#introspectionHistory").innerHTML=obs.length?obs.slice(0,6).map(o=>`<div><b>Self-observation</b><span>${new Date(o.created_at).toLocaleString()} · ${esc(o.observation_type)}</span><span>${esc(JSON.stringify(o.evidence))}</span></div>`).join(""):'<p>No introspection snapshots yet.</p>';
 $("#experiments").innerHTML=exps.length?exps.map(x=>`<div class="item"><b>${esc(x.question)}</b><small>${esc(x.status)} · ${new Date(x.created_at).toLocaleString()}</small><p><strong>Hypothesis:</strong> ${esc(x.hypothesis)}</p><p><strong>Method:</strong> ${esc(x.method)}</p><p><strong>Expected:</strong> ${esc(x.expected_observation||"Not specified")}</p><p><strong>Result:</strong> ${esc(x.result||"Not recorded")}</p><p><strong>Interpretation:</strong> ${esc(x.interpretation||"Not recorded")}</p><textarea rows="2" data-exp-result="${esc(x.id)}" placeholder="Record observed result">${esc(x.result||"")}</textarea><textarea rows="2" data-exp-interpretation="${esc(x.id)}" placeholder="Interpretation and limitations">${esc(x.interpretation||"")}</textarea><div class="experiment-actions"><select data-exp-status="${esc(x.id)}"><option ${x.status==='planned'?'selected':''}>planned</option><option ${x.status==='running'?'selected':''}>running</option><option ${x.status==='completed'?'selected':''}>completed</option><option ${x.status==='inconclusive'?'selected':''}>inconclusive</option><option ${x.status==='abandoned'?'selected':''}>abandoned</option></select><button class="secondary" data-exp-update="${esc(x.id)}">Save experiment update</button></div></div>`).join(""):'<p>No experiments saved. Start with a testable question.</p>';
}
$("#introspectBtn").addEventListener("click",async()=>{try{const r=await api("/api/consciousness/introspect",{method:"POST",body:"{}"});$("#introspectionResult").textContent=`Snapshot captured. Messages: ${r.measured_counts.messages}; research runs: ${r.measured_counts.research_runs}; concepts: ${r.measured_counts.concepts}; stored memories: ${r.measured_counts.memories}. These are software-state measurements, not evidence of subjective experience.`;await refresh();}catch(e){alert("Introspection failed: "+e.message);}});
$("#experimentForm").addEventListener("submit",async e=>{e.preventDefault();try{await api("/api/consciousness/experiments",{method:"POST",body:JSON.stringify({question:$("#expQuestion").value.trim(),hypothesis:$("#expHypothesis").value.trim(),method:$("#expMethod").value.trim(),expected_observation:$("#expExpected").value.trim()})});e.target.reset();await refresh();}catch(err){alert("Could not save experiment: "+err.message);}});
$("#experiments").addEventListener("click",async e=>{const id=e.target.dataset.expUpdate;if(!id)return;const select=document.querySelector(`[data-exp-status="${CSS.escape(id)}"]`);const existing=(state.consciousness_experiments||[]).find(x=>x.id===id);try{await api(`/api/consciousness/experiments/${id}`,{method:"PATCH",body:JSON.stringify({status:select.value,result:document.querySelector(`[data-exp-result="${CSS.escape(id)}"]`).value,interpretation:document.querySelector(`[data-exp-interpretation="${CSS.escape(id)}"]`).value})});await refresh();}catch(err){alert("Could not update experiment: "+err.message);}});

function renderDocuments(rows){const host=$("#documents");if(!host)return;host.innerHTML=rows.length?rows.map(d=>'<div class="item"><b>'+esc(d.filename)+'</b><small>'+new Date(d.created_at).toLocaleString()+'</small><button class="secondary" data-delete-doc="'+esc(d.id)+'">Remove file</button></div>').join(""):'<p>No files uploaded yet.</p>';}
$("#uploadForm")?.addEventListener("submit",async e=>{e.preventDefault();const file=$("#documentFile").files[0];if(!file)return;$("#uploadStatus").textContent="Uploading…";const data=new FormData();data.append("file",file);try{const r=await fetch("/api/documents",{method:"POST",body:data,headers:{"X-Nexus-Key":nexusKey}});if(!r.ok)throw new Error((await r.text()).slice(0,200));const out=await r.json();$("#uploadStatus").textContent=out.filename+" saved · "+out.characters+" characters";$("#uploadForm").reset();await refresh();}catch(err){$("#uploadStatus").textContent="Upload failed: "+err.message;}});
$("#documents")?.addEventListener("click",async e=>{const id=e.target.dataset.deleteDoc;if(!id)return;try{await api("/api/documents/"+id,{method:"DELETE"});await refresh();}catch(err){alert(err.message);}});
$("#suggestConnections")?.addEventListener("click",async()=>{const host=$("#connectionSuggestions");host.innerHTML='<div class="item">Finding explainable cross-domain overlaps…</div>';try{const r=await api("/api/connections/suggest",{method:"POST",body:"{}"});host.innerHTML='<div class="item"><b>'+r.suggestions.length+' possible links</b><small>'+esc(r.method)+'</small></div>'+r.suggestions.map(s=>'<div class="item"><b>'+esc(s.source)+' ↔ '+esc(s.target)+'</b><p>Shared terms: '+esc(s.shared_terms.join(", "))+'</p><small>'+esc(s.reason)+'</small><button class="secondary" data-accept-source="'+esc(s.source_id)+'" data-accept-target="'+esc(s.target_id)+'">Add relationship</button></div>').join("");if(!r.suggestions.length)host.innerHTML+='<p>No overlaps found. Add richer concept descriptions.</p>';}catch(err){host.textContent="Suggestion error: "+err.message;}});
$("#connectionSuggestions")?.addEventListener("click",async e=>{const a=e.target.dataset.acceptSource,b=e.target.dataset.acceptTarget;if(!a||!b)return;try{await api("/api/edges",{method:"POST",body:JSON.stringify({source_id:a,target_id:b,relation:"possible_cross_domain_overlap",evidence:"Suggested by shared vocabulary; human review required.",confidence:0.35})});await refresh();$("#suggestConnections").click();}catch(err){alert(err.message);}});

$("#loginForm")?.addEventListener("submit",async e=>{e.preventDefault();const key=$("#accessKey").value;$("#loginError").textContent="Checking…";try{await unlockWorkspace(key);}catch(err){$("#loginError").textContent=err.message;}});
$("#lockWorkspace")?.addEventListener("click",()=>{sessionStorage.removeItem("nexus_access_key");nexusKey="";$("#loginOverlay").hidden=false;$("#accessKey").value="";});
$("#downloadBackup")?.addEventListener("click",async()=>{try{const r=await fetch("/api/backup",{headers:{"X-Nexus-Key":nexusKey}});if(!r.ok)throw new Error("Backup failed");const blob=await r.blob();const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="nexus-omega-backup.json";a.click();URL.revokeObjectURL(a.href);}catch(e){alert(e.message);}});
if(nexusKey){unlockWorkspace(nexusKey).catch(()=>{sessionStorage.removeItem("nexus_access_key");nexusKey="";$("#loginOverlay").hidden=false;});}
else if($("#loginOverlay"))$("#loginOverlay").hidden=false;

$("#runs")?.addEventListener("click",async e=>{const id=e.target.dataset.export;if(!id)return;try{const r=await fetch("/api/export/"+encodeURIComponent(id),{headers:{"X-Nexus-Key":nexusKey}});if(!r.ok)throw new Error("Report download failed");const blob=await r.blob();const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="nexus-research-report.md";a.click();URL.revokeObjectURL(a.href);}catch(err){alert(err.message);}});
