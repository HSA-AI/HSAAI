"""Bounded, deterministic DAG of explicit read-only tool calls.
No implicit argument inference, result-to-input binding or model dispatch.
"""
import re
from .tools import validate_tool

MAX_STEPS = 4
STEP_ID = re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,31}')


def normalize_steps(steps):
    if not isinstance(steps,list) or not 1 <= len(steps) <= MAX_STEPS:
        raise ValueError('Invalid number of steps')
    by_id = {}
    for raw in steps:
        if not isinstance(raw,dict) or set(raw) != {'id','tool_id','arguments','depends_on'}:
            raise ValueError('Invalid step fields')
        sid, deps = raw['id'], raw['depends_on']
        if not isinstance(sid,str) or not STEP_ID.fullmatch(sid) or sid in by_id:
            raise ValueError('Invalid or duplicate step id')
        if (not isinstance(deps,list) or len(deps)>MAX_STEPS-1 or
                any(not isinstance(d,str) or not STEP_ID.fullmatch(d) for d in deps) or
                len(set(deps))!=len(deps) or sid in deps):
            raise ValueError('Invalid dependencies')
        tool, args = validate_tool(raw['tool_id'], raw['arguments'])
        by_id[sid] = {'id':sid,'tool_id':raw['tool_id'],'arguments':args,'depends_on':sorted(deps)}
    if any(d not in by_id for s in by_id.values() for d in s['depends_on']):
        raise ValueError('Unknown dependency')
    # Stable order independent of JSON property or task array ordering.
    ordered, done = [], set()
    while len(done)<len(by_id):
        ready = sorted(sid for sid,s in by_id.items() if sid not in done and set(s['depends_on'])<=done)
        if not ready: raise ValueError('Dependency cycle')
        for sid in ready:
            ordered.append(by_id[sid]); done.add(sid)
    return ordered


def execute_steps(ordered, invoke):
    """Domain-invalid branches block dependants; security/runtime errors abort the DAG."""
    results, states = [], {}
    for step in ordered:
        sid = step['id']
        out = {'id':sid,'tool_id':step['tool_id']}
        if any(states[d]!='completed' for d in step['depends_on']):
            out['status']='blocked_dependency'
        else:
            try:
                out['preview']=invoke(step['tool_id'],step['arguments'])
                out['status']='completed'
            except ValueError:
                out['status']='invalid_arguments'
        states[sid]=out['status']; results.append(out)
    count=sum(s=='completed' for s in states.values())
    return results,count


# Narrow mapping from specialist classifier labels to the only matching preview tool.
# Other labels require manual tool selection; numeric fields are never inferred.
from types import MappingProxyType
SUGGESTED_TOOLS = MappingProxyType({
    ('hr','payroll_calculation'):'hr.payroll_preview',
    ('it','incident_management'):'it.incident_cues',
    ('it','security_incident'):'it.incident_cues',
    ('finance','budget_variance'):'finance.budget_variance',
    ('procurement','landed_cost'):'procurement.quotation_total',
    ('procurement','total_cost'):'procurement.quotation_total',
    ('legal','legal_risk'):'legal.risk_score',
    ('operations','reorder_point'):'operations.reorder_point',
    ('knowledge','citation'):'knowledge.citation_coverage',
    ('executive','kpi_tracking'):'executive.target_attainment',
})


def suggest_tools(runtime,message,allowed):
    from .registry import AGENTS,CATALOG_KEYS
    from .tools import TOOLS
    route=runtime.infer('Intent',message)
    tasks=route.get('tasks',[]);proposals=route.get('proposals',[])
    if len(tasks)>MAX_STEPS or len(proposals)>MAX_STEPS:
        raise ValueError('At most four explicit tasks')
    suggestions=[];unresolved=max(0,len(tasks)-len(proposals))
    for proposal in proposals:
        key=proposal.get('agent');agent=CATALOG_KEYS.get(key)
        if agent not in allowed or key not in AGENTS:
            unresolved+=1;continue
        prediction=runtime.infer(AGENTS[key],proposal['query'])
        label=prediction.get('intent')
        tool_id=SUGGESTED_TOOLS.get((agent,label)) if prediction.get('abstained') is False else None
        if tool_id is None:
            unresolved+=1;continue
        tool=TOOLS[tool_id]
        suggestions.append({'agent':agent,'intent':label,'tool_id':tool_id,
                            'required_fields':list(tool.fields),'arguments_required':True})
    return {'mode':'advisory_tool_suggestions','suggestions':suggestions,'unresolved_count':unresolved,
            'requires_human_review':True,'dispatch_allowed':False,'business_action_executed':False}
