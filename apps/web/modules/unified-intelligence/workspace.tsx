'use client';
import { useEffect,useState } from 'react';
import { useAuth } from '@/lib/auth-provider';
import { useTranslation } from 'react-i18next';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { usePilot } from './use-pilot';
import { webTransport } from './transport';
import { type Obj } from './contract';
import { agentNames,strings,errorText,type Lang } from './labels';
const fieldClass='w-full rounded-xl border border-hsa-border bg-hsa-bg p-3 text-sm text-hsa-black dark:bg-[#171717] dark:text-white';
const outputClass='whitespace-pre-wrap break-all rounded-xl bg-hsa-bg p-3 text-xs leading-6 dark:bg-[#171717]';
export function IntelligenceWorkspace(){
  const {user}=useAuth(); const {i18n}=useTranslation();const lang:Lang=(i18n.language||'ar').startsWith('ar')?'ar':'en';
  const [epoch,setEpoch]=useState(0);const [visible,setVisible]=useState(true);
  useEffect(()=>{const change=()=>{setVisible(!document.hidden);if(document.hidden)setEpoch(e=>e+1);};const hide=()=>{setVisible(false);setEpoch(e=>e+1);};const show=()=>setVisible(!document.hidden);document.addEventListener('visibilitychange',change);window.addEventListener('pagehide',hide);window.addEventListener('pageshow',show);return()=>{document.removeEventListener('visibilitychange',change);window.removeEventListener('pagehide',hide);window.removeEventListener('pageshow',show);};},[]);
  if(!user?.roles.includes('hsaai_admin'))return <p role="status">{strings[lang].restricted}</p>;
  return visible?<Workspace key={`${user.sub}:${user.tenant_id}:${user.workspace_id}:${epoch}`} lang={lang}/>:null;
}
function Workspace({lang}:{lang:Lang}){
  const s=strings[lang],p=usePilot(webTransport);
  const [text,setText]=useState(''),[toolId,setToolId]=useState(''),[values,setValues]=useState<Record<string,string>>({}),[deps,setDeps]=useState<string[]>([]);
  const [lookup,setLookup]=useState('');
  useEffect(()=>{if(p.error===401||p.error===403){setText('');setToolId('');setValues({});setDeps([]);}},[p.error]);
  const tool=p.tools.find(t=>t.tool_id===toolId); const [now,setNow]=useState(Date.now());
  useEffect(()=>{const id=window.setInterval(()=>setNow(Date.now()),1000);return()=>window.clearInterval(id);},[]);
  const reset=()=>{p.reset();setText('');setToolId('');setValues({});setDeps([]);setLookup('');};
  const result=p.result as Obj|null;
  const evidence=result&&Array.isArray(result.results)&&result.generated===false?result.results:null;
  const expired=!!p.prepared&&p.prepared.expires_at*1000<=now;
  return <div dir={lang==='ar'?'rtl':'ltr'} className="space-y-4 min-w-0">
    <header className="rounded-2xl bg-[#050505] p-5 text-white border border-[#FFC901]">
      <p className="text-xs text-[#FFC901] font-semibold tracking-wide">HSAAI · ALPHA 7.6</p><h1 className="text-2xl font-bold mt-2">{s.title}</h1><p className="text-sm mt-2">{s.subtitle}</p>
      <p className="text-xs mt-4 text-[#FFC901]">{s.engines}</p><div className="grid grid-cols-1 sm:grid-cols-3 gap-2 mt-2">{['HSAAI Dialogue','HSAAI Intent','HSAAI-KNOW Pulse'].map(x=><div key={x} className="rounded-lg bg-[#252525] p-3 text-sm" dir="ltr">{x}</div>)}</div>
      <div className="grid grid-cols-4 sm:grid-cols-8 gap-2 mt-3">{agentNames.map(n=><span key={n} className="rounded-lg border border-[#555] py-2 text-center text-xs" title="Catalog only">{n}</span>)}</div>
    </header>
    <div className="flex flex-wrap items-center gap-2"><Button variant="secondary" onClick={reset}>{s.reset}</Button>{p.busy&&<span role="status">{s.busy}</span>}</div>
    {p.error!==null&&<p role="alert" className="rounded-xl border border-red-500 p-3 text-sm">{errorText(p.error,lang)}</p>}
    <Card><label className="block text-sm font-bold mb-2" htmlFor="pilot-message">{s.message}</label><textarea id="pilot-message" value={text} maxLength={2000} onChange={e=>setText(e.target.value)} disabled={p.busy} rows={4} className={fieldClass} autoComplete="off"/>
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-2 mt-3">{([{k:'plan',label:s.plan},{k:'orchestration/suggest',label:s.suggest},{k:'knowledge/search',label:s.search},{k:'knowledge/graph/search',label:s.graph}] as const).map(a=><Button key={a.k} disabled={p.busy||!text.trim()} onClick={()=>void p.ask(a.k,text)}>{a.label}</Button>)}</div>
    </Card>
    <div className="grid gap-4 xl:grid-cols-2">
      <Card><h2 className="font-bold mb-2">{s.tools}</h2><Button disabled={p.busy} onClick={()=>{setToolId('');setValues({});setDeps([]);void p.load();}}>{s.load}</Button>
        {p.tools.length===0?<p className="text-sm mt-3">{s.empty}</p>:<div className="space-y-3 mt-3"><label htmlFor="pilot-tool" className="block text-sm">{s.tool}</label><select id="pilot-tool" className={fieldClass} value={toolId} disabled={p.busy} onChange={e=>{setToolId(e.target.value);setValues({});setDeps([]);}}><option value="">{s.choose}</option>{p.tools.map(t=><option key={t.tool_id} value={t.tool_id}>{t.tool_id}</option>)}</select>
          {tool&&<><p className="text-sm" dir="ltr">{tool.description}</p>{tool.fields.map(f=><label className="block text-sm" key={f}><span dir="ltr">{f}</span><input className={fieldClass} dir={f==='text'?'auto':'ltr'} disabled={p.busy} value={values[f]||''} onChange={e=>setValues(v=>({...v,[f]:e.target.value}))} autoComplete="off" maxLength={f==='text'?500:24}/></label>)}
          <p className="text-xs">{s.help}</p><Button disabled={p.busy} onClick={()=>void p.preview(tool,values)}>{s.preview}</Button>
          {p.steps.length>0&&<fieldset className="space-y-1"><legend className="text-xs">{s.dependencies}</legend>{p.steps.map(step=><label key={step.id} className="flex gap-2 text-sm items-center"><input type="checkbox" disabled={p.busy} checked={deps.includes(step.id)} onChange={e=>setDeps(old=>e.target.checked?[...old,step.id]:old.filter(x=>x!==step.id))}/><span dir="ltr">{step.id} · {step.tool_id}</span></label>)}</fieldset>}
          <Button variant="secondary" disabled={p.busy||p.steps.length>=4} onClick={()=>{p.add(tool,values,deps);setDeps([]);}}>{s.add}</Button></>}
        </div>}
      </Card>
      <Card><h2 className="font-bold mb-2">{s.draft}</h2>{p.steps.map(step=><div key={step.id} className="mb-2 rounded-xl border border-hsa-border p-3 text-sm"><b dir="ltr">{step.id} · {step.tool_id}</b><div className="text-xs" dir="ltr">{step.depends_on.length?`← ${step.depends_on.join(', ')}`:'—'}</div></div>)}
        <div className="flex flex-wrap gap-2"><Button variant="secondary" disabled={p.busy} onClick={()=>{p.clearSteps();setDeps([]);}}>{s.clear}</Button><Button disabled={p.busy||!p.steps.length} onClick={()=>void p.prepare()}>{s.prepare}</Button></div>
        {p.prepared&&<div className="mt-4 space-y-3 rounded-xl border border-hsa-gold p-3"><h3 className="font-bold">{s.review}</h3><p className="text-xs">{s.expiry}: {new Date(p.prepared.expires_at*1000).toLocaleTimeString(lang)}</p><pre className={outputClass} dir="ltr">{JSON.stringify(p.prepared.steps,null,2)}</pre><label className="flex gap-2 items-start text-sm"><input type="checkbox" checked={p.confirmed} disabled={p.busy||p.attempted||expired} onChange={e=>p.setConfirmed(e.target.checked)}/>{s.confirm}</label><Button disabled={p.busy||!p.confirmed||p.attempted||expired} onClick={()=>void p.execute()}>{s.execute}</Button></div>}
        {p.attempted&&<p className="text-sm mt-3" role="status">{s.attempted}</p>}<div className="mt-3 space-y-2"><label className="block text-xs" htmlFor="pilot-plan-id">{s.planId}</label><input id="pilot-plan-id" dir="ltr" className={fieldClass} value={lookup||p.planId} maxLength={32} disabled={p.busy} onChange={e=>setLookup(e.target.value)} autoComplete="off"/><Button variant="secondary" disabled={p.busy||!/^[a-f0-9]{32}$/.test(lookup||p.planId)} onClick={()=>void p.status(lookup||p.planId)}>{s.status}</Button></div>
      </Card>
    </div>
    {result&&<Card><h2 className="font-bold mb-3">{s.output}</h2>{evidence!==null?<><p className="text-sm mb-3">{s.evidence}</p>{evidence.length===0&&<p>{s.noEvidence}</p>}{evidence.map((entry,i)=>{const e=entry as Obj;return <article key={i} className="rounded-xl border border-hsa-border p-3 mb-3"><p className="text-xs break-all" dir="ltr">{String(e?.doc_id)} · chunk {String(e?.chunk_index)} · score {String(e?.score)}</p><p className="mt-2 whitespace-pre-wrap break-words" dir="auto">{String(e?.text||'')}</p></article>;})}<pre dir="ltr" className={outputClass}>{JSON.stringify({...result,results:undefined},null,2)}</pre></>:<pre dir="ltr" className={outputClass}>{JSON.stringify(result,null,2)}</pre>}</Card>}
  </div>;
}
