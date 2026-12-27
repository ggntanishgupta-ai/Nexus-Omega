from __future__ import annotations

"""Research-grade functional approximations inspired by GWT and active inference.
No endpoint in this module measures or establishes subjective experience.
"""
import json, math, os, sqlite3, uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

DB_PATH = Path(os.getenv("NEXUS_DB", Path(__file__).resolve().parent.parent / "data" / "nexus.db"))
router = APIRouter(prefix="/api/cognitive", tags=["experimental-cognition"])

def stamp(): return datetime.now(timezone.utc).isoformat()
def connect():
    c=sqlite3.connect(DB_PATH, timeout=20); c.row_factory=sqlite3.Row
    c.execute("PRAGMA busy_timeout=20000"); return c

def init():
    DB_PATH.parent.mkdir(parents=True,exist_ok=True)
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS world_variables(id TEXT PRIMARY KEY, project_id TEXT, name TEXT, value_json TEXT, confidence REAL, updated_at TEXT, UNIQUE(project_id,name));
        CREATE TABLE IF NOT EXISTS world_observations(id TEXT PRIMARY KEY, project_id TEXT, variable TEXT, value_json TEXT, reliability REAL, source TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS inference_actions(id TEXT PRIMARY KEY, project_id TEXT, description TEXT, predicted_outcome TEXT, epistemic_value REAL, pragmatic_value REAL, risk REAL, score REAL, selected INTEGER, created_at TEXT);
        CREATE TABLE IF NOT EXISTS integration_snapshots(id TEXT PRIMARY KEY, project_id TEXT, modules_json TEXT, links_json TEXT, metrics_json TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS process_snapshots(id TEXT PRIMARY KEY, project_id TEXT, state_json TEXT, created_at TEXT);
        CREATE INDEX IF NOT EXISTS idx_world_obs ON world_observations(project_id,variable,created_at);
        """)
init()

class VariableIn(BaseModel):
    project_id:str="default"; name:str=Field(min_length=1,max_length=100)
    value:Any; confidence:float=Field(default=.5,ge=0,le=1)
class ObservationIn(BaseModel):
    project_id:str="default"; variable:str=Field(min_length=1,max_length=100)
    value:Any; reliability:float=Field(default=.8,ge=0,le=1)
    source:str=Field(default="user_or_environment",max_length=300)
class ActionOption(BaseModel):
    description:str=Field(min_length=3,max_length=500)
    predicted_outcome:str=Field(min_length=1,max_length=1000)
    epistemic_value:float=Field(default=.5,ge=0,le=1)
    pragmatic_value:float=Field(default=.5,ge=0,le=1)
    risk:float=Field(default=.2,ge=0,le=1)
class ActionSet(BaseModel):
    project_id:str="default"; actions:list[ActionOption]=Field(min_length=1,max_length=20)
class IntegrationIn(BaseModel):
    project_id:str="default"
    modules:list[str]=Field(min_length=2,max_length=40)
    links:list[tuple[str,str]]=Field(default_factory=list,max_length=200)
class ProcessIn(BaseModel):
    project_id:str="default"
    active_module:str=Field(default="orchestrator",max_length=100)
    current_task:str=Field(default="",max_length=1000)
    uncertainty:float=Field(default=.5,ge=0,le=1)
    memory_items:int=Field(default=0,ge=0)
    pending_predictions:int=Field(default=0,ge=0)
    recent_errors:int=Field(default=0,ge=0)

@router.post("/world/variables")
def set_variable(b:VariableIn):
    t=stamp(); vid=str(uuid.uuid4())
    with connect() as c:
        c.execute("""INSERT INTO world_variables VALUES(?,?,?,?,?,?)
        ON CONFLICT(project_id,name) DO UPDATE SET value_json=excluded.value_json,confidence=excluded.confidence,updated_at=excluded.updated_at""",
        (vid,b.project_id,b.name,json.dumps(b.value,ensure_ascii=False),b.confidence,t))
        row=dict(c.execute("SELECT * FROM world_variables WHERE project_id=? AND name=?",(b.project_id,b.name)).fetchone())
    row["value"]=json.loads(row.pop("value_json")); return row

@router.get("/world")
def get_world(project_id:str="default"):
    with connect() as c:
        rows=[dict(x) for x in c.execute("SELECT * FROM world_variables WHERE project_id=? ORDER BY name",(project_id,))]
        obs=[dict(x) for x in c.execute("SELECT * FROM world_observations WHERE project_id=? ORDER BY created_at DESC LIMIT 30",(project_id,))]
    for x in rows:x["value"]=json.loads(x.pop("value_json"))
    for x in obs:x["value"]=json.loads(x.pop("value_json"))
    return {"variables":rows,"recent_observations":obs,"note":"World state is a partial, evidence-dependent model, not direct access to reality."}

@router.post("/world/observe")
def observe(b:ObservationIn):
    t=stamp(); oid=str(uuid.uuid4())
    with connect() as c:
        c.execute("INSERT INTO world_observations VALUES(?,?,?,?,?,?,?)",(oid,b.project_id,b.variable,json.dumps(b.value,ensure_ascii=False),b.reliability,b.source,t))
        row=c.execute("SELECT * FROM world_variables WHERE project_id=? AND name=?",(b.project_id,b.variable)).fetchone()
        # Numeric observations use a reliability-weighted update; other values replace only when reliable.
        if row:
            old=json.loads(row["value_json"]); conf=float(row["confidence"])
            if isinstance(old,(int,float)) and isinstance(b.value,(int,float)):
                prior_w=max(.01,conf); obs_w=max(.01,b.reliability)
                new=(old*prior_w+b.value*obs_w)/(prior_w+obs_w)
            else:new=b.value if b.reliability>=conf else old
            new_conf=1-(1-conf)*(1-b.reliability)
            c.execute("UPDATE world_variables SET value_json=?,confidence=?,updated_at=? WHERE project_id=? AND name=?",
                      (json.dumps(new,ensure_ascii=False),new_conf,t,b.project_id,b.variable))
        else:
            c.execute("INSERT INTO world_variables VALUES(?,?,?,?,?,?)",(str(uuid.uuid4()),b.project_id,b.variable,json.dumps(b.value,ensure_ascii=False),b.reliability,t))
            new=b.value; new_conf=b.reliability
    return {"observation_id":oid,"variable":b.variable,"updated_value":new,"updated_confidence":round(new_conf,5),"update_rule":"reliability-weighted numeric update or confidence-gated categorical update"}

@router.post("/actions/select")
def select_action(b:ActionSet):
    # Transparent expected-free-energy-inspired heuristic, not a full generative active-inference model.
    ranked=[]
    for a in b.actions:
        score=.45*a.epistemic_value+.55*a.pragmatic_value-.65*a.risk
        ranked.append({**a.model_dump(),"score":round(score,5)})
    ranked.sort(key=lambda x:x["score"],reverse=True); t=stamp()
    with connect() as c:
        for i,a in enumerate(ranked):
            c.execute("INSERT INTO inference_actions VALUES(?,?,?,?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),b.project_id,a["description"],a["predicted_outcome"],a["epistemic_value"],a["pragmatic_value"],a["risk"],a["score"],int(i==0),t))
    return {"selected_action":ranked[0],"ranked_actions":ranked,"objective":"0.45 epistemic value + 0.55 pragmatic value - 0.65 risk","caveat":"Heuristic action ranking only; no calibrated generative model or guarantee of optimal behaviour."}

@router.post("/integration/evaluate")
def evaluate_integration(b:IntegrationIn):
    modules=list(dict.fromkeys(b.modules)); known=set(modules)
    valid={(a,z) for a,z in b.links if a in known and z in known and a!=z}
    # Undirected connected components, density and reachability are descriptive graph metrics.
    adj={m:set() for m in modules}
    for a,z in valid:adj[a].add(z);adj[z].add(a)
    seen=set(); components=[]
    for m in modules:
        if m in seen:continue
        stack=[m]; seen.add(m); comp=[]
        while stack:
            q=stack.pop();comp.append(q)
            for n in adj[q]:
                if n not in seen:seen.add(n);stack.append(n)
        components.append(comp)
    n=len(modules); possible=n*(n-1)/2
    density=len(valid)/possible if possible else 0
    connected=1/len(components) if components else 0
    avg_degree=(2*len(valid)/n) if n else 0
    metrics={"module_count":n,"link_count":len(valid),"graph_density":round(density,5),
             "component_count":len(components),"largest_component_fraction":round(max(map(len,components),default=0)/max(1,n),5),
             "connectivity_proxy":round(connected,5),"average_degree":round(avg_degree,5)}
    sid=str(uuid.uuid4()); t=stamp()
    with connect() as c:c.execute("INSERT INTO integration_snapshots VALUES(?,?,?,?,?,?)",(sid,b.project_id,json.dumps(modules),json.dumps(sorted(valid)),json.dumps(metrics),t))
    return {"id":sid,"metrics":metrics,"components":components,"interpretation":"Graph integration proxies describe declared module links only. They are not IIT Phi, causal integration, or a consciousness measurement."}

@router.post("/self-monitor/snapshot")
def process_snapshot(b:ProcessIn):
    state={"active_module":b.active_module,"current_task":b.current_task,"uncertainty":b.uncertainty,
           "memory_items":b.memory_items,"pending_predictions":b.pending_predictions,"recent_errors":b.recent_errors,
           "captured_at":stamp()}
    sid=str(uuid.uuid4())
    with connect() as c:c.execute("INSERT INTO process_snapshots VALUES(?,?,?,?)",(sid,b.project_id,json.dumps(state),state["captured_at"]))
    alerts=[]
    if b.uncertainty>=.75:alerts.append("High uncertainty: seek more evidence before strong claims.")
    if b.recent_errors>=3:alerts.append("Repeated recent errors: review assumptions and recent updates.")
    if b.pending_predictions:alerts.append("Predictions remain unevaluated; avoid treating them as confirmed.")
    return {"id":sid,"process_state":state,"alerts":alerts,"epistemic_note":"This is structured software-state monitoring, not introspective subjective awareness."}

@router.get("/self-monitor/history")
def process_history(project_id:str="default"):
    with connect() as c:rows=[dict(x) for x in c.execute("SELECT * FROM process_snapshots WHERE project_id=? ORDER BY created_at DESC LIMIT 20",(project_id,))]
    for x in rows:x["state"]=json.loads(x.pop("state_json"))
    return {"snapshots":rows}
