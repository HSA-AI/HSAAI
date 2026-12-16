"""Human-confirmed, one-use advisory DAG. No business mutations or autonomous dispatch."""
import hashlib
import hmac
import json
import os
import re
import secrets
import time
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from backend_core.db.models import AdvisoryPlanExecution as Ledger, AuditLog
from backend_core import enterprise_tools as et
from unified_runtime.dag import normalize_steps, execute_steps, suggest_tools
from unified_runtime.tools import TOOLS
from unified_runtime.runtime import Runtime, RuntimeUnavailable

TTL_SECONDS = 300

class PlanConflict(RuntimeError): pass
class PlanMissing(RuntimeError): pass


def _identity(claims):
    if os.getenv('HSAAI_ORCHESTRATION_PILOT','0')!='1':
        raise et.ToolUnavailable('Orchestration pilot disabled')
    return et.identity(claims)


def _key():
    key=os.getenv('HSAAI_ORCHESTRATION_HMAC_KEY','')
    if not re.fullmatch('[0-9a-fA-F]{64}',key) or len(set(key.lower()))<8:
        raise et.ToolUnavailable('Orchestration key unavailable')
    return bytes.fromhex(key)


def _fingerprint(plan_id, scope, ordered):
    # Keyed digest, not an unkeyed hash of potentially low-entropy input values.
    data=json.dumps(['advisory-dag-v1',plan_id,scope,ordered],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
    return hmac.new(_key(),data,hashlib.sha256).hexdigest()


def _scope_query(db, plan_id, scope):
    actor,tenant,workspace=scope
    return db.query(Ledger).filter(Ledger.plan_id==plan_id,Ledger.actor==actor,
                                 Ledger.tenant_id==tenant,Ledger.workspace_id==workspace)


def _authorize(db, scope, claims, ordered, action):
    _,tenant,workspace=scope
    if not {TOOLS[s['tool_id']].agent for s in ordered} <= et.allowed_agents(db,claims,tenant,workspace):
        raise et.ToolDenied('Agent not available')
    for item in ordered:
        et.enforce_policy(claims, action, item['tool_id'])


def _audit(db, scope, plan_id, status):
    actor,tenant,workspace=scope
    db.add(AuditLog(actor=actor,tenant_id=tenant,workspace_id=workspace,
                    action='advisory_plan',resource=plan_id,
                    success=status in ('awaiting_confirmation','running','completed'),detail=status))


def _id(plan_id):
    if not isinstance(plan_id,str) or not re.fullmatch('[0-9a-f]{32}',plan_id):
        raise ValueError('Invalid plan ID')


def suggest(message,claims):
    scope=_identity(claims)
    actor,tenant,workspace=scope
    if not isinstance(message,str) or not 1<=len(message.strip())<=2000:
        raise ValueError('Invalid message')
    try:
        with et.SessionLocal() as db:
            allowed=et.allowed_agents(db,claims,tenant,workspace)
        result=suggest_tools(Runtime(os.getenv('HSAAI_UNIFIED_BUNDLE','')),message,allowed)
        with et.SessionLocal() as db:
            if not {s['agent'] for s in result['suggestions']}<=et.allowed_agents(db,claims,tenant,workspace):
                raise et.ToolDenied('Agent not available')
            db.add(AuditLog(actor=actor,tenant_id=tenant,workspace_id=workspace,
                            action='advisory_tool_suggestions',resource='neural',success=True,detail='completed'))
            db.commit()
        return result
    except (RuntimeUnavailable,OSError,SQLAlchemyError):
        raise et.ToolUnavailable('Tool suggestions unavailable') from None


def prepare(steps, claims):
    scope=_identity(claims)
    ordered=normalize_steps(steps)
    plan_id=secrets.token_hex(16)
    fingerprint=_fingerprint(plan_id,scope,ordered)
    expiry=int(time.time())+TTL_SECONDS
    actor,tenant,workspace=scope
    try:
        with et.SessionLocal() as db:
            _authorize(db,scope,claims,ordered,'orchestration.prepare')
            db.add(Ledger(plan_id=plan_id,tenant_id=tenant,workspace_id=workspace,actor=actor,
                          fingerprint=fingerprint,expires_at=expiry,status='awaiting_confirmation',
                          step_count=len(ordered),completed_count=0))
            _audit(db,scope,plan_id,'awaiting_confirmation')
            db.commit()
    except SQLAlchemyError:
        raise et.ToolUnavailable('Plan store unavailable') from None
    return {'mode':'read_only_dag','plan_id':plan_id,'status':'awaiting_confirmation',
            'expires_at':expiry,'steps':ordered,'requires_explicit_confirmation':True,
            'business_action_executed':False,'dispatch_allowed':False}


def _claim(plan_id,scope,ordered,claims):
    fingerprint=_fingerprint(plan_id,scope,ordered)
    try:
        with et.SessionLocal() as db:
            query=_scope_query(db,plan_id,scope)
            row=query.first()
            if row is None: raise PlanMissing('Plan not found')
            if row.status!='awaiting_confirmation' or row.expires_at<=int(time.time()):
                raise PlanConflict('Plan expired or already consumed')
            if not hmac.compare_digest(row.fingerprint,fingerprint):
                raise PlanConflict('Reviewed plan differs')
            _authorize(db,scope,claims,ordered,'orchestration.execute')
            # Compare-and-set committed before any computation; concurrent/replayed calls cannot win twice.
            changed=query.filter(Ledger.status=='awaiting_confirmation',Ledger.fingerprint==fingerprint,
                                 Ledger.expires_at>int(time.time())).update(
                {Ledger.status:'running',Ledger.updated_at:func.now()},synchronize_session=False)
            if changed!=1: raise PlanConflict('Plan expired or already consumed')
            _audit(db,scope,plan_id,'running'); db.commit()
    except SQLAlchemyError:
        raise et.ToolUnavailable('Plan claim unavailable') from None


def _finish(plan_id,scope,status,count,*,claims=None,ordered=None):
    try:
        with et.SessionLocal() as db:
            if claims is not None: _authorize(db,scope,claims,ordered,'orchestration.execute')
            changed=_scope_query(db,plan_id,scope).filter(Ledger.status=='running').update(
                {Ledger.status:status,Ledger.completed_count:count,Ledger.updated_at:func.now()},synchronize_session=False)
            if changed!=1: raise et.ToolUnavailable('Plan state unavailable')
            _audit(db,scope,plan_id,status); db.commit()
    except SQLAlchemyError:
        raise et.ToolUnavailable('Plan finalization unavailable') from None


def execute(plan_id,steps,confirmed,claims):
    scope=_identity(claims); _id(plan_id)
    if confirmed is not True: raise ValueError('Explicit confirmation required')
    ordered=normalize_steps(steps)
    _claim(plan_id,scope,ordered,claims)
    try:
        # Each tool retains its own pre/post authorization and audit checks.
        def invoke(tool,args):
            et.enforce_policy(claims,'orchestration.execute',tool)
            return et.execute_preview(tool,args,claims)
        results,count=execute_steps(ordered,invoke)
        status='completed' if count==len(ordered) else 'partial' if count else 'failed'
        _finish(plan_id,scope,status,count,claims=claims,ordered=ordered)
    except (et.ToolDenied,et.ToolUnavailable):
        # Suppress all results on authorization or infrastructure failure. Never release a consumed plan.
        _finish(plan_id,scope,'failed',0)
        raise
    except Exception:
        # Unanticipated worker errors still consume the plan and never disclose intermediate results.
        _finish(plan_id,scope,'failed',0)
        raise et.ToolUnavailable('Plan execution unavailable') from None
    return {'mode':'read_only_dag','plan_id':plan_id,'status':status,'steps':results,
            'completed_count':count,'requires_human_review':True,'business_action_executed':False,
            'dispatch_allowed':False}


def status(plan_id,claims):
    scope=_identity(claims); _id(plan_id)
    try:
        with et.SessionLocal() as db:
            row=_scope_query(db,plan_id,scope).first()
            if row is None: raise PlanMissing('Plan not found')
            state='expired' if row.status=='awaiting_confirmation' and row.expires_at<=int(time.time()) else row.status
            return {'plan_id':plan_id,'status':state,'step_count':row.step_count,
                    'completed_count':row.completed_count,'expires_at':row.expires_at,'results_stored':False}
    except SQLAlchemyError:
        raise et.ToolUnavailable('Plan store unavailable') from None
