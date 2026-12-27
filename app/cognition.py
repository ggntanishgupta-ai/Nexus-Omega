from __future__ import annotations

"""Experimental cognitive architecture for NEXUS Omega.

Implements measurable functional mechanisms inspired by Global Workspace Theory,
active inference and metacognition. It does not establish phenomenal consciousness.
"""

import asyncio
import json
import math
import os
import re
import sqlite3
import uuid
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

DB_PATH = Path(os.getenv("NEXUS_DB", Path(__file__).resolve().parent.parent / "data" / "nexus.db"))
router = APIRouter(prefix="/api", tags=["cognition"])
STOP = set("""about above after again against all also among and any are around because been before being between both but can could did does doing down during each few for from further had has have having here how into its itself just more most not now off once only other our out over own same she should some such than that the their them then there these they this those through too under until very was were what when where which while who why will with would your""".split())


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def db():
    c = sqlite3.connect(DB_PATH, timeout=20)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA busy_timeout=20000")
    return c


def init():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS workspace_broadcasts(
          id TEXT PRIMARY KEY, project_id TEXT NOT NULL, content TEXT NOT NULL,
          winning_module TEXT NOT NULL, score REAL NOT NULL, candidates_json TEXT NOT NULL,
          created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS cognition_goals(
          id TEXT PRIMARY KEY, project_id TEXT NOT NULL, goal TEXT NOT NULL,
          priority REAL NOT NULL DEFAULT 0.5, status TEXT NOT NULL DEFAULT 'active',
          success_criteria TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS cognition_predictions(
          id TEXT PRIMARY KEY, project_id TEXT NOT NULL, prediction TEXT NOT NULL,
          expected TEXT NOT NULL, confidence REAL NOT NULL, observed TEXT NOT NULL DEFAULT '',
          error_score REAL, status TEXT NOT NULL DEFAULT 'pending',
          created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS cognition_beliefs(
          id TEXT PRIMARY KEY, project_id TEXT NOT NULL, claim TEXT NOT NULL,
          confidence REAL NOT NULL, evidence TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'provisional',
          created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_workspace_created ON workspace_broadcasts(created_at);
        CREATE INDEX IF NOT EXISTS idx_goals_status ON cognition_goals(project_id,status);
        CREATE INDEX IF NOT EXISTS idx_predictions_status ON cognition_predictions(project_id,status);
        """)
init()


class Candidate(BaseModel):
    module: str = Field(min_length=2, max_length=80)
    content: str = Field(min_length=3, max_length=3000)
    salience: float = Field(default=0.5, ge=0, le=1)
    confidence: float = Field(default=0.5, ge=0, le=1)
    uncertainty: float = Field(default=0.5, ge=0, le=1)
    relevance: float = Field(default=0.5, ge=0, le=1)
    tags: list[str] = Field(default_factory=list, max_length=20)


class WorkspaceIn(BaseModel):
    project_id: str = "default"
    candidates: list[Candidate] = Field(min_length=1, max_length=30)


class GoalIn(BaseModel):
    project_id: str = "default"
    goal: str = Field(min_length=5, max_length=1000)
    priority: float = Field(default=0.5, ge=0, le=1)
    success_criteria: str = Field(default="", max_length=1500)


class PredictionIn(BaseModel):
    project_id: str = "default"
    prediction: str = Field(min_length=5, max_length=1000)
    expected: str = Field(min_length=1, max_length=1500)
    confidence: float = Field(default=0.5, ge=0, le=1)


class PredictionOutcome(BaseModel):
    observed: str = Field(min_length=1, max_length=2000)
    error_score: float = Field(ge=0, le=1)


class BeliefIn(BaseModel):
    project_id: str = "default"
    claim: str = Field(min_length=5, max_length=1500)
    confidence: float = Field(ge=0, le=1)
    evidence: str = Field(min_length=3, max_length=3000)


class FederatedSearchIn(BaseModel):
    query: str = Field(min_length=3, max_length=500)
    max_results_per_provider: int = Field(default=6, ge=1, le=15)


def workspace_score(x: Candidate) -> float:
    # Explicit, inspectable heuristic; this is not a neural correlate of awareness.
    return round(0.30*x.salience + 0.25*x.relevance + 0.25*x.uncertainty + 0.20*x.confidence, 5)


@router.get("/cognition/dashboard")
def cognition_dashboard():
    with db() as c:
        broadcasts = [dict(x) for x in c.execute(
            "SELECT * FROM workspace_broadcasts WHERE project_id='default' ORDER BY created_at DESC LIMIT 8")]
        goals = [dict(x) for x in c.execute(
            "SELECT * FROM cognition_goals WHERE project_id='default' ORDER BY CASE status WHEN 'active' THEN 0 ELSE 1 END, priority DESC, created_at DESC LIMIT 20")]
        predictions = [dict(x) for x in c.execute(
            "SELECT * FROM cognition_predictions WHERE project_id='default' ORDER BY created_at DESC LIMIT 12")]
        beliefs = [dict(x) for x in c.execute(
            "SELECT * FROM cognition_beliefs WHERE project_id='default' ORDER BY updated_at DESC LIMIT 20")]
        counts = {
            "broadcasts": c.execute("SELECT COUNT(*) FROM workspace_broadcasts").fetchone()[0],
            "active_goals": c.execute("SELECT COUNT(*) FROM cognition_goals WHERE status='active'").fetchone()[0],
            "pending_predictions": c.execute("SELECT COUNT(*) FROM cognition_predictions WHERE status='pending'").fetchone()[0],
            "beliefs": c.execute("SELECT COUNT(*) FROM cognition_beliefs").fetchone()[0],
        }
    return {
        "architecture": ["global_workspace", "self_model", "episodic_memory", "active_inference_approximation", "metacognitive_monitor"],
        "counts": counts, "broadcasts": broadcasts, "goals": goals, "predictions": predictions, "beliefs": beliefs,
        "epistemic_note": "These are functional computational mechanisms inspired by cognitive theories. Their presence does not demonstrate subjective experience."
    }


@router.post("/cognition/workspace")
def submit_workspace(body: WorkspaceIn):
    ranked = sorted(
        [{"module": x.module, "content": x.content, "score": workspace_score(x),
          "salience": x.salience, "relevance": x.relevance, "uncertainty": x.uncertainty,
          "confidence": x.confidence, "tags": x.tags} for x in body.candidates],
        key=lambda x: x["score"], reverse=True
    )
    winner = ranked[0]
    bid = str(uuid.uuid4())
    with db() as c:
        c.execute("INSERT INTO workspace_broadcasts VALUES(?,?,?,?,?,?,?)",
                  (bid, body.project_id, winner["content"], winner["module"], winner["score"], json.dumps(ranked), utcnow()))
    return {"id": bid, "winner": winner, "broadcast": winner["content"], "ranked_candidates": ranked,
            "broadcast_targets": ["reasoning", "memory", "planning", "self_monitor", "research"],
            "selection_rule": "0.30 salience + 0.25 relevance + 0.25 uncertainty + 0.20 confidence",
            "note": "A software attention/broadcast mechanism, not evidence of conscious awareness."}


@router.post("/cognition/goals")
def create_goal(body: GoalIn):
    gid, stamp = str(uuid.uuid4()), utcnow()
    with db() as c:
        c.execute("INSERT INTO cognition_goals VALUES(?,?,?,?,?,?,?,?)",
                  (gid, body.project_id, body.goal, body.priority, "active", body.success_criteria, stamp, stamp))
    return {"id": gid, "goal": body.goal, "status": "active", "created_at": stamp}


@router.post("/cognition/predictions")
def create_prediction(body: PredictionIn):
    pid, stamp = str(uuid.uuid4()), utcnow()
    with db() as c:
        c.execute("INSERT INTO cognition_predictions VALUES(?,?,?,?,?,?,?,?,?,?)",
                  (pid, body.project_id, body.prediction, body.expected, body.confidence, "", None, "pending", stamp, stamp))
    return {"id": pid, "status": "pending", "confidence": body.confidence}


@router.post("/cognition/predictions/{prediction_id}/outcome")
def record_outcome(prediction_id: str, body: PredictionOutcome):
    with db() as c:
        row = c.execute("SELECT * FROM cognition_predictions WHERE id=?", (prediction_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Prediction not found")
        c.execute("UPDATE cognition_predictions SET observed=?,error_score=?,status='evaluated',updated_at=? WHERE id=?",
                  (body.observed, body.error_score, utcnow(), prediction_id))
    return {"id": prediction_id, "status": "evaluated", "prediction_error": body.error_score,
            "learning_signal": "Large error: revise the model or assumptions." if body.error_score >= 0.5 else "Small error: retain cautiously and continue testing."}


@router.post("/cognition/beliefs")
def record_belief(body: BeliefIn):
    bid, stamp = str(uuid.uuid4()), utcnow()
    status = "provisional" if body.confidence < 0.8 else "strongly_supported_candidate"
    with db() as c:
        c.execute("INSERT INTO cognition_beliefs VALUES(?,?,?,?,?,?,?,?)",
                  (bid, body.project_id, body.claim, body.confidence, body.evidence, status, stamp, stamp))
    return {"id": bid, "status": status, "warning": "Confidence is not truth; inspect the evidence and possible counterevidence."}


def tokens(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z][a-z0-9-]{2,}", text.lower()) if w not in STOP and not w.isdigit()]


def tfidf_vectors(texts: list[str]) -> list[dict[str, float]]:
    docs = [Counter(tokens(t)) for t in texts]
    n = max(1, len(docs))
    df = Counter()
    for d in docs:
        df.update(d.keys())
    vectors = []
    for d in docs:
        v = {w: count * (math.log((1+n)/(1+df[w]))+1) for w,count in d.items()}
        norm = math.sqrt(sum(x*x for x in v.values())) or 1
        vectors.append({w:x/norm for w,x in v.items()})
    return vectors


def cosine(a: dict[str,float], b: dict[str,float]) -> float:
    if len(a) > len(b):
        a,b=b,a
    return sum(v*b.get(k,0) for k,v in a.items())


@router.post("/knowledge/discover")
def discover_knowledge():
    with db() as c:
        docs = [dict(x) for x in c.execute("SELECT id,filename,content FROM documents WHERE project_id='default' ORDER BY created_at DESC")]
        concepts = [dict(x) for x in c.execute("SELECT * FROM concepts WHERE project_id='default' ORDER BY label")]
        edges = {(x["source_id"],x["target_id"]) for x in c.execute("SELECT source_id,target_id FROM edges WHERE project_id='default'")}
    # Extract candidate terms from uploaded text using corpus-level TF-IDF; humans approve graph edges.
    candidate_terms: Counter[str] = Counter()
    term_sources: dict[str, set[str]] = {}
    for doc in docs:
        words = tokens(doc["content"])
        freq = Counter(words)
        for term, count in freq.most_common(80):
            if len(term) >= 4:
                candidate_terms[term] += count
                term_sources.setdefault(term, set()).add(doc["filename"])
    created = []
    with db() as c:
        existing = {x["label"].lower() for x in concepts}
        for term, freq in candidate_terms.most_common(60):
            if term.lower() in existing:
                continue
            cid = str(uuid.uuid4())
            provenance = json.dumps([{"type":"document","name":name} for name in sorted(term_sources[term])])
            c.execute("INSERT INTO concepts(id,project_id,label,domain,summary,confidence,provenance) VALUES(?,?,?,?,?,?,?)",
                      (cid,"default",term,"Extracted candidate",f"Automatically extracted term; frequency={freq}. Review the original documents before treating it as a concept.",0.25,provenance))
            created.append({"id":cid,"label":term,"source_documents":sorted(term_sources[term]),"confidence":0.25})
    # TF-IDF similarity links concepts using their labels and summaries; not a substitute for semantic validation.
    concepts = concepts + [{"id":x["id"],"label":x["label"],"domain":"Extracted candidate",
                            "summary":" ".join(x["source_documents"])} for x in created]
    vectors = tfidf_vectors([x["label"]+" "+x.get("summary","") for x in concepts])
    suggestions = []
    for i,a in enumerate(concepts):
        for j in range(i+1,len(concepts)):
            b=concepts[j]
            if a.get("domain","").lower()==b.get("domain","").lower():
                continue
            score=cosine(vectors[i],vectors[j])
            if score >= 0.08 and (a["id"],b["id"]) not in edges and (b["id"],a["id"]) not in edges:
                suggestions.append({"source_id":a["id"],"target_id":b["id"],"source":a["label"],"target":b["label"],
                                    "similarity":round(score,3),"relation":"possible_topic_similarity",
                                    "evidence":"TF-IDF term similarity over concept labels/descriptions; inspect original sources."})
    suggestions.sort(key=lambda x:x["similarity"],reverse=True)
    return {"documents_scanned":len(docs),"concepts_created":created[:60],"suggestions":suggestions[:40],
            "method":"Corpus TF-IDF; lexical statistical similarity, not semantic understanding or scientific proof."}


async def _safe_json(client: httpx.AsyncClient, url: str, params: dict[str,Any], provider: str, limit: int):
    try:
        r=await client.get(url,params=params)
        r.raise_for_status()
        return provider,r.json(),None
    except Exception as exc:
        return provider,None,type(exc).__name__


async def federated_search(query: str, limit: int):
    headers={"User-Agent":"NEXUS-Omega/0.6 (open research prototype; contact: github.com/ggntanishgupta-ai/Nexus-Omega)"}
    timeout=httpx.Timeout(18.0,connect=8.0)
    async with httpx.AsyncClient(timeout=timeout,headers=headers,follow_redirects=True) as client:
        tasks=[
            _safe_json(client,"https://api.crossref.org/works",{"query":query,"rows":limit},"Crossref",limit),
            _safe_json(client,"https://api.openalex.org/works",{"search":query,"per-page":limit},"OpenAlex",limit),
            _safe_json(client,"https://api.semanticscholar.org/graph/v1/paper/search",{"query":query,"limit":limit,"fields":"title,abstract,url,year,externalIds"},"Semantic Scholar",limit),
            _safe_json(client,"https://www.ebi.ac.uk/europepmc/webservices/rest/search",{"query":query,"format":"json","pageSize":limit,"resultType":"core"},"Europe PMC",limit),
        ]
        results=await asyncio.gather(*tasks)
        try:
            ar=await client.get("https://export.arxiv.org/api/query",params={"search_query":"all:"+query.replace(" ","+"),"start":0,"max_results":limit})
            ar.raise_for_status()
            root=ET.fromstring(ar.text)
            ns={"a":"http://www.w3.org/2005/Atom"}
            arxiv=[{"title":(e.findtext("a:title",default="",namespaces=ns)).strip().replace("\n"," "),
                    "abstract":(e.findtext("a:summary",default="",namespaces=ns)).strip(),
                    "url":e.findtext("a:id",default="",namespaces=ns),
                    "year":e.findtext("a:published",default="",namespaces=ns)[:4]} for e in root.findall("a:entry",ns)]
            results.append(("arXiv",{"entries":arxiv},None))
        except Exception as exc:
            results.append(("arXiv",None,type(exc).__name__))
    records=[]; providers={}
    for provider,payload,error in results:
        if error:
            providers[provider]={"ok":False,"error":error,"count":0}; continue
        items=[]
        if provider=="Crossref":
            items=payload.get("message",{}).get("items",[])
            mapped=[{"title":(x.get("title") or ["Untitled"])[0],"abstract":re.sub("<[^>]+>"," ",x.get("abstract","") or "")[:1800],
                     "url":("https://doi.org/"+x["DOI"]) if x.get("DOI") else x.get("URL",""),"year":str((x.get("published") or {}).get("date-parts",[[""]])[0][0]),"provider":provider} for x in items]
        elif provider=="OpenAlex":
            items=payload.get("results",[])
            mapped=[]
            for x in items:
                inv=x.get("abstract_inverted_index") or {}; words=[""]*(max((max(v) for v in inv.values()),default=-1)+1)
                for word,positions in inv.items():
                    for pos in positions: words[pos]=word
                mapped.append({"title":x.get("title") or "Untitled","abstract":" ".join(words)[:1800],
                               "url":x.get("doi") or x.get("id",""),"year":str(x.get("publication_year") or ""),"provider":provider})
        elif provider=="Semantic Scholar":
            items=payload.get("data",[])
            mapped=[{"title":x.get("title") or "Untitled","abstract":x.get("abstract") or "",
                     "url":x.get("url") or "","year":str(x.get("year") or ""),"provider":provider} for x in items]
        elif provider=="Europe PMC":
            items=payload.get("resultList",{}).get("result",[])
            mapped=[{"title":x.get("title") or "Untitled","abstract":x.get("abstractText") or "",
                     "url":("https://europepmc.org/article/MED/"+x["pmid"]) if x.get("pmid") else ("https://europepmc.org/article/MED/"+x.get("id","")),
                     "year":str(x.get("firstPublicationDate") or "")[:4],"provider":provider} for x in items]
        else:
            items=payload.get("entries",[])
            mapped=[{**x,"provider":provider} for x in items]
        providers[provider]={"ok":True,"count":len(mapped)}
        records.extend(mapped)
    seen=set(); unique=[]
    for x in records:
        key=(x["title"].strip().lower(),x["url"])
        if x["title"] and key not in seen:
            seen.add(key); unique.append(x)
    return {"query":query,"providers":providers,"sources":unique,
            "coverage_note":"Five open scholarly indexes were queried: Crossref, OpenAlex, Semantic Scholar, Europe PMC and arXiv. This is not every publisher or database; access, rate limits and indexing coverage vary.",
            "retrieved":len(unique)}


@router.post("/research/federated")
async def research_federated(body: FederatedSearchIn):
    try:
        return await federated_search(body.query,body.max_results_per_provider)
    except Exception as exc:
        raise HTTPException(502, f"Federated search failed: {type(exc).__name__}")
