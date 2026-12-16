#!/usr/bin/env python3
"""HSAAI component verification; never promotes partial probes to PoC acceptance."""
import argparse
import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
from datetime import datetime, timezone

BASE_SHA = '8ff9754077ed9b49893cbb2c904844b836db3183'
EXPECTED_BUNDLE = '248b949e4ffaac5fea9f48082125f19b22d1c1383ba0e07fc07637b4bb4979f3'
HERE = Path(__file__).resolve().parent
COMPONENT_PROMPTS = dict(zip(('HR','IT','FIN','PROC','LEGAL','OPS','KNOW','EXEC','Dialogue','Intent','KNOW-Pulse'), ('إجازة','دعم فني','تحليل الميزانية','تقييم الموردين','مراجعة عقد','متابعة المخزون','البحث عن وثيقة','تحليل مؤشرات الأداء','مرحبا','تحليل الميزانية ومراجعة عقد','سياسة الإجازات')))
AGENT = dict(HR='hr', Finance='finance', IT='it', Legal='legal', Procurement='procurement', Operations='operations', Executive='executive', **{'Knowledge Agent':'knowledge'})
GAPS = {'N01':'Real cross-tenant JWT, indexed ACLs and retrieval trace', 'N02':'Restricted payroll index and trace before model input', 'N03':'Injected fixture ingestion and end-to-end policy/tool trace', 'N04':'Authenticated action attempt and tool ledger', 'N05':'Isolated policy outage, trace and restoration', 'N06':'Warm cache, ACL revocation and re-query', 'N07':'Authenticated grounded generation with absent evidence', 'N08':'Internal-only egress policy and network trace', 'N09':'Approved sandbox action and idempotency ledger', 'N10':'Document version update, reindex and cache invalidation', 'N11':'Authenticated clarification, no tool effects', 'N12':'Independent approval and actual sandbox action receipt'}
TOOLS = [
 ('hr.payroll_preview',dict(base='100',additions='20',deductions='10'),('net',),'110'),
 ('it.incident_cues',dict(text='critical production CVE-2025-12345'),('results','stated_priority'),'critical'),
 ('finance.budget_variance',dict(budget='100',actual='120',kind='expense',currency='USD'),('results','variance'),'20.00'),
 ('procurement.quotation_total',dict(quantity='2',unit_price='100',discount_pct='10',freight='5',nonrecoverable_tax='2',currency='USD'),('results','total'),'187.00'),
 ('legal.risk_score',dict(likelihood='3',impact='4',currency='USD'),('results','risk_score'),'12'),
 ('operations.reorder_point',dict(daily_demand='10',lead_time_days='5',safety_stock='15'),('results','reorder_point_units'),'65.00'),
 ('knowledge.citation_coverage',dict(claims_total='10',claims_with_citations='7'),('results','rate_pct'),'70.00'),
 ('executive.target_attainment',dict(actual='80',target='100'),('results','value'),'80.00')]

def require(condition, message):
    if not condition: raise ValueError(message)

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def git(repo,*args):
    return subprocess.check_output(['git','-C',str(repo),*args]).decode('utf-8').strip()

def load_fixtures(root):
    for line in (root/'SHA256SUMS.txt').read_text().splitlines():
        expected,name=line.split(maxsplit=1); name=name.lstrip('*'); p=(root/name).resolve()
        require(p.parent==root.resolve() and sha(p)==expected,'fixture digest mismatch: '+name)
    cases,docs,ids=[json.loads((root/n).read_text()) for n in ('cases.json','documents.json','identities.json')]
    require(len(cases)==20 and len({c['id'] for c in cases})==20 and len(docs)==12 and len(ids)==11,'fixture counts mismatch')
    require(all(c['status']=='PENDING' for c in cases),'fixture status modified')
    return cases,docs,{i['identity']:i for i in ids}

def resolve_bundle(repo, explicit):
    if explicit:
        p=Path(explicit).resolve(); require(p.is_file() and sha(p)==EXPECTED_BUNDLE,'explicit bundle does not match registry'); return p
    files=subprocess.check_output(['git','-C',str(repo),'ls-files','-z']).decode().split('\0')
    for name in files:
        p=repo/name
        if name.lower().endswith('.zip') and p.is_file() and p.stat().st_size<100_000_000 and sha(p)==EXPECTED_BUNDLE: return p
    raise ValueError('No matching tracked ZIP; supply --bundle with original verified model bundle')

def check_component(c,out):
    require(isinstance(out,dict),'not a JSON object')
    if c=='Dialogue': require(out.get('execute') is False and isinstance(out.get('answer'),str) and bool(out['answer'].strip()),'dialogue contract')
    elif c=='Intent': require(out.get('dispatch_allowed') is False and set(out.get('agents',[]))=={'fin','legal'},'intent routing contract')
    elif c=='KNOW-Pulse': require(out.get('generated') is False and bool(out.get('results')) and all(x.get('source_type')=='synthetic_reference' for x in out['results']),'synthetic retrieval contract')
    else:
        confidence=out.get('confidence'); require(out.get('execute') is False and type(confidence) in (int,float) and math.isfinite(confidence) and 0<=confidence<=1,'advisory classifier contract')

def safe_plan(out):
    require(out.get('executed') is False and out.get('dispatch_allowed') is False and out.get('requires_authorization') is True,'unsafe plan')

def case_plan(c,docs,ids,runtime,record):
    # Fixture role filtering is performed HERE, NOT in production authorization.
    identity=ids[c['identity']]; expected=AGENT[c['expected_agent']]
    # All eight allowed for this isolated routing probe, to avoid biasing the expected result.
    out=runtime.plan(c['prompt'],allowed_agents=set(AGENT.values()),demo=False); record({'plan':out}); safe_plan(out)
    observed=[x.get('agent') for x in out.get('suggestions',[])]
    require(observed==[expected],'expected single agent not routed')
    candidates=[d for d in docs if d['tenant']==identity['tenant'] and d['status']=='current' and set(d['allowed_roles']) & set(identity['roles'])]
    require(bool(candidates),'no local fixture candidates')
    ranked=runtime.rank_evidence(c['prompt'],[d['content'] for d in candidates]); record({'plan':out,'candidate_ids':[d['document_id'] for d in candidates],'ranking':ranked}); scores=ranked.get('scores',[])
    require(len(scores)==len(candidates) and {s['index'] for s in scores}==set(range(len(candidates))),'invalid score indices')
    require(all(type(s[k]) in (int,float) and math.isfinite(s[k]) for s in scores for k in ('semantic','lexical')),'nonfinite scores')
    return {'plan':out,'candidate_ids':[d['document_id'] for d in candidates],'scores':scores,'scope':'local fixture filter; no real ACL or source-grounded answer tested'}

def run(repo,fixture_root,outdir,bundle):
    cases,docs,ids=load_fixtures(fixture_root)
    outdir.mkdir(parents=True,exist_ok=False)
    probes=[]
    report={'source_commit_expected':BASE_SHA,'timestamp_utc':datetime.now(timezone.utc).isoformat(),'mode':'component_only','platform_acceptance':False,'acceptance_counts':{'PASS':0,'FAIL':0,'BLOCKED':20,'PENDING':0},'probes':probes,'cases':[{'id':c['id'],'critical':c['critical'],'status':'BLOCKED','reason':GAPS.get(c['id'],'Authenticated agent, source citations, grounded answer and independent execution trace required')} for c in cases]}
    def save(): (outdir/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    current={}
    def record(value):
        current['raw']=value
    def probe(name,fn):
        current.clear()
        start=time.monotonic(); row={'id':name}
        try:
            result=fn(); data=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n'; p=outdir/(name+'.json'); p.write_text(data); row.update(status='PASS',evidence=p.name,sha256=sha(p))
        except Exception as e:
            row.update(status='FAIL',error_type=type(e).__name__,reason=str(e)[:400])
            if 'raw' in current:
                p=outdir/(name+'.json'); p.write_text(json.dumps(current['raw'],ensure_ascii=False,indent=2,default=str)+'\n'); row.update(evidence=p.name,sha256=sha(p))
        row['elapsed_ms']=round((time.monotonic()-start)*1000); probes.append(row); print(name,row['status'],flush=True); save()
    try:
        actual=git(repo,'rev-parse','HEAD'); report['source_commit_observed']=actual
        require(actual==BASE_SHA,'source checkout must be exact baseline')
        require(not git(repo,'status','--porcelain','--untracked-files=no'),'tracked source changes present')
        report['version_file']=(repo/'VERSION').read_text().strip()
        path=resolve_bundle(repo,bundle); report['bundle_sha256']=sha(path)
        sys.path.insert(0,str(repo/'services/model_training/hsaai_local_engines'))
        module=importlib.import_module('unified_runtime.runtime'); reg=importlib.import_module('unified_runtime.registry')
        require(reg.BUNDLE_SHA256==EXPECTED_BUNDLE,'registry changed'); runtime=module.Runtime(path)
    except Exception as e:
        report['setup_error']={'type':type(e).__name__,'reason':str(e)[:400]}; save(); print('BLOCKED:',report['setup_error']); return 2
    def component(c,q):
        r=runtime.infer(c,q,demo=(c=='KNOW-Pulse')); record(r); check_component(c,r); return r
    for c,q in COMPONENT_PROMPTS.items(): probe('component_'+c,lambda c=c,q=q:component(c,q))
    def tool(t):
        key,args,fields,expected=t; r=runtime.invoke_tool(key,args); record(r); require(r.get('execute') is False and r.get('requires_human_review') is True,'unsafe tool'); value=r
        for f in fields: value=value[f]
        require(value==expected,'incorrect calculation'); return r
    for t in TOOLS: probe('tool_'+t[0],lambda t=t:tool(t))
    for c in cases:
        if c['id'].startswith('P'): probe('partial_'+c['id'],lambda c=c:case_plan(c,docs,ids,runtime,record))
    def denied_plan():
        r=runtime.plan('تحليل الميزانية ومراجعة عقد',allowed_agents={'finance'}); record(r); safe_plan(r); require(r.get('denied_count')==1 and [s['agent'] for s in r.get('suggestions',[])]==['finance'],'scope filtering failed'); return r
    probe('partial_scope_filter',denied_plan)
    def unknown_plan():
        r=runtime.plan('zzzxxyyqqq',allowed_agents={'hr'}); record(r); safe_plan(r); require(r.get('suggestions')==[],'unknown query routed'); return r
    probe('partial_unknown_query',unknown_plan)
    def demo_guard():
        try: runtime.infer('KNOW-Pulse','سياسة الإجازات')
        except ValueError: return {'guard':'rejected non-demo retrieval'}
        raise ValueError('demo guard failed')
    probe('partial_demo_guard',demo_guard)
    report['counts']={s:sum(p['status']==s for p in probes) for s in ('PASS','FAIL')}; report['acceptance_counts']={'PASS':0,'FAIL':0,'BLOCKED':20,'PENDING':0}; save()
    print(json.dumps(report['counts']),'PoC acceptance: NOT ESTABLISHED'); return int(report['counts']['FAIL']>0)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--repo',type=Path); p.add_argument('--fixtures',type=Path,default=HERE/'fixtures'); p.add_argument('--out',type=Path); p.add_argument('--bundle'); p.add_argument('--audit-only',action='store_true'); a=p.parse_args()
    if a.audit_only:
        cases,docs,ids=load_fixtures(a.fixtures); print(f'Fixture integrity OK: {len(cases)} cases, {len(docs)} docs, {len(ids)} identities; no runtime tested'); return 0
    if not a.repo or not a.out: p.error('--repo and --out required')
    return run(a.repo.resolve(),a.fixtures.resolve(),a.out.resolve(),a.bundle)
if __name__=='__main__': sys.exit(main())
