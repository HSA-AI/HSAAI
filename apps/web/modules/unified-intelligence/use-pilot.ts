import { useCallback, useEffect, useRef, useState } from 'react';
import { type Json, type Obj, type Tool, type Step, type Prepared, type Transport, PilotError, errorStatus, pathAllowed, parseCatalog, parsePrepared, normalizeSteps, executionBody, safeResult, makeArguments, messageBody } from './contract';

/** In-memory only. No offline queue, automatic retries, query cache or token access. */
export function usePilot(transport: Transport) {
  const [tools,setTools]=useState<Tool[]>([]);
  const [steps,setSteps]=useState<Step[]>([]);
  const [prepared,setPrepared]=useState<Prepared|null>(null);
  const [planId,setPlanId]=useState('');
  const [confirmed,setConfirmed]=useState(false);
  const [result,setResult]=useState<Json|null>(null);
  const [error,setError]=useState<number|null>(null);
  const [busy,setBusy]=useState(false);
  const [attempted,setAttempted]=useState(false);
  const flight=useRef<AbortController|null>(null);
  const consumed=useRef(new Set<string>());
  const reset=useCallback(()=>{
    flight.current?.abort(); flight.current=null;
    setTools([]);setSteps([]);setPrepared(null);setPlanId('');setConfirmed(false);setResult(null);setError(null);setBusy(false);setAttempted(false);
  },[]);
  useEffect(()=>()=>{flight.current?.abort();flight.current=null;},[]);
  const run=async(path:string,method:'GET'|'POST',build:()=>Obj|undefined,accept:(v:Json)=>void)=>{
    if(flight.current) return;
    const controller=new AbortController();flight.current=controller;setBusy(true);setError(null);setResult(null);
    const timer=setTimeout(()=>controller.abort(),195000);
    try {
      if(!pathAllowed(path,method))throw new PilotError(422);
      const body=build();
      const v=await transport(path,method,body,controller.signal);
      if(flight.current!==controller)return;
      if(controller.signal.aborted)throw new PilotError(503);
      accept(v);
    }catch(e){if(flight.current===controller){const code=errorStatus(e);setError(code);if(code===401||code===403){setTools([]);setSteps([]);setPrepared(null);setConfirmed(false);}}}
    finally{clearTimeout(timer);if(flight.current===controller){flight.current=null;setBusy(false);}}
  };
  const invalidate=()=>{setPrepared(null);setConfirmed(false);setAttempted(false);setResult(null);setError(null);};
  return {tools,steps,prepared,planId,confirmed,result,error,busy,attempted,reset,
    setConfirmed:(v:boolean)=>{if(!flight.current)setConfirmed(v);},
    load:()=>run('tools','GET',()=>{setTools([]);setSteps([]);invalidate();return undefined;},v=>{setTools(parseCatalog(v));}),
    ask:(path:'plan'|'orchestration/suggest'|'knowledge/search'|'knowledge/graph/search',text:string)=>run(path,'POST',()=>path.startsWith('knowledge/')?{query:messageBody(text).message,top_k:3}:messageBody(text),v=>setResult(safeResult(path,v))),
    preview:(tool:Tool,values:Record<string,string>)=>run('tools/preview','POST',()=>({tool_id:tool.tool_id,arguments:makeArguments(tool,values)}),v=>setResult(safeResult('tools/preview',v))),
    add:(tool:Tool,values:Record<string,string>,deps:string[])=>{
      if(flight.current)return;
      try{const id=`s${steps.length+1}`; const next=normalizeSteps([...steps,{id,tool_id:tool.tool_id,arguments:makeArguments(tool,values),depends_on:deps}],tools);setSteps(next);invalidate();}
      catch(e){setError(errorStatus(e));}
    },
    clearSteps:()=>{if(!flight.current){setSteps([]);invalidate();}},
    prepare:()=>{let normalized:Step[]=[];return run('orchestration/prepare','POST',()=>{normalized=normalizeSteps(steps,tools);invalidate();return {steps:normalized};},v=>{const p=parsePrepared(v,normalized);setPrepared(p);setPlanId(p.plan_id);});},
    execute:()=>{
      if(flight.current||!prepared||attempted||consumed.current.has(prepared.plan_id))return;
      // An attempted confirmation is never replayed, even if the response is lost.
      let body:Obj;try{body=executionBody(prepared,confirmed);}catch(e){setError(errorStatus(e));return;}
      consumed.current.add(prepared.plan_id);setAttempted(true);setConfirmed(false);
      return run('orchestration/execute','POST',()=>body,v=>{const r=safeResult('orchestration/execute',v);if((r as Obj).plan_id!==prepared.plan_id)throw new PilotError(502);setResult(r);});
    },
    status:(id=planId)=>{if(id)return run(`orchestration/status/${id}`,'GET',()=>undefined,v=>setResult(safeResult(`orchestration/status/${id}`,v)));},
  };
}
