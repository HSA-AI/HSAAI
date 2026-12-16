"""Admin-only, read-only tool pilot using the existing catalog and audit table.
No connector calls, writes to business data, or automatic model dispatch.
"""
import os
from sqlalchemy.exc import SQLAlchemyError
from backend_core.db.database import SessionLocal
from backend_core.db.models import AuditLog
from backend_core.department_agents.service import list_agents, user_can_use_agent
from common.security.request_policy import verified_scope
from unified_runtime.runtime import Runtime, RuntimeUnavailable
from unified_runtime.tools import validate_tool, describe_tools
from backend_core.security import sovereign_pilot as policy


class ToolDenied(RuntimeError): pass
class ToolUnavailable(RuntimeError): pass


def enforce_policy(claims, action, tool_id=None):
    try:
        policy.authorize(claims, action, tool_id=tool_id)
    except policy.PolicyDenied:
        raise ToolDenied("Policy denied") from None
    except policy.PolicyUnavailable:
        raise ToolUnavailable("Policy unavailable") from None


def identity(claims):
    if os.getenv('HSAAI_UNIFIED_PILOT','0')!='1' or os.getenv('HSAAI_AGENT_TOOLS_PILOT','0')!='1':
        raise ToolUnavailable('Tool pilot disabled')
    roles=claims.get('roles')
    actor=claims.get('sub')
    if (not isinstance(roles,list) or any(not isinstance(r,str) for r in roles) or 'hsaai_admin' not in roles or
        not isinstance(actor,str) or not actor.strip() or len(actor)>128):
        raise ToolDenied('Platform administrator required')
    try:
        tenant, workspace=verified_scope(claims)
    except ValueError:
        raise ToolDenied('Verified scope required') from None
    if any(v=='default' or len(v)>64 for v in (tenant,workspace)):
        raise ToolDenied('Explicit non-default scope required')
    return actor,tenant,workspace


def allowed_agents(db, claims, tenant, workspace):
    return {a.key for a in list_agents(db,tenant,workspace) if user_can_use_agent(claims,a)}


def catalog(claims):
    _,tenant,workspace=identity(claims)
    try:
        with SessionLocal() as db:
            return {'mode':'read_only_tool_pilot','tools':describe_tools(allowed_agents(db,claims,tenant,workspace))}
    except SQLAlchemyError:
        raise ToolUnavailable('Tool catalog unavailable') from None


def audit(db, actor, tenant, workspace, tool_id, outcome):
    # Static metadata only: no argument values, incident text, credentials or results.
    db.add(AuditLog(actor=actor,tenant_id=tenant,workspace_id=workspace,
                    action='agent_tool_preview',resource=tool_id,success=outcome=='completed',detail=outcome))
    db.commit()


def execute_preview(tool_id, arguments, claims):
    actor,tenant,workspace=identity(claims)
    tool,clean=validate_tool(tool_id,arguments)
    try:
        # A disabled agent cannot invoke tools. Scope is taken only from verified claims.
        with SessionLocal() as db:
            if tool.agent not in allowed_agents(db,claims,tenant,workspace):
                raise ToolDenied('Agent not available')
        enforce_policy(claims, 'tools.preview', tool_id)
        try:
            result=Runtime(os.getenv('HSAAI_UNIFIED_BUNDLE','')).invoke_tool(tool_id,clean)
        except (RuntimeUnavailable,OSError,ValueError) as exc:
            with SessionLocal() as db:
                audit(db,actor,tenant,workspace,tool_id,'invalid_arguments' if isinstance(exc,ValueError) else 'runtime_unavailable')
            if isinstance(exc,ValueError):
                raise ValueError('Invalid tool arguments') from None
            raise ToolUnavailable('Tool runtime unavailable') from None
        # Fresh session: check whether the agent was disabled during computation.
        with SessionLocal() as db:
            if tool.agent not in allowed_agents(db,claims,tenant,workspace):
                audit(db,actor,tenant,workspace,tool_id,'scope_changed')
                raise ToolDenied('Agent not available')
            try:
                enforce_policy(claims, 'tools.preview', tool_id)
            except (ToolDenied, ToolUnavailable):
                audit(db,actor,tenant,workspace,tool_id,'policy_changed')
                raise
            audit(db,actor,tenant,workspace,tool_id,'completed')
        return {'mode':'read_only_tool_pilot','tool_id':tool_id,'agent':tool.agent,
                'result':result,'computation_completed':True,'business_action_executed':False,
                'dispatch_allowed':False,'requires_human_review':True,'audit_recorded':True}
    except SQLAlchemyError:
        # Do not return a successful result if the authorization/audit store fails.
        raise ToolUnavailable('Tool authorization or audit unavailable') from None
