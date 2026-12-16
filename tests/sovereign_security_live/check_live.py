"""Real Keycloak-issued tokens + real OPA through the actual unified API router.
SQLite metadata fixture only; no private model archive, full gateway or production DB.
"""
import asyncio
import base64
import copy
import json
import os
from unittest.mock import patch
import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from backend_core import enterprise_tools as et, local_engine_router as lr
from backend_core.db.models import DepartmentAgent, AuditLog, AdvisoryPlanExecution
from backend_core.security import sovereign_pilot as sp, rbac

BASE='/v1/local-engines/unified/'
KEY='finance.budget_variance'
ARGS={'budget':'100','actual':'120','kind':'expense','currency':'USD'}
STEPS=[{'id':'budget','tool_id':KEY,'arguments':ARGS,'depends_on':[]}]
BLOCKED={'id':'hr','tool_id':'hr.payroll_preview','arguments':{'base':'100','additions':'20','deductions':'10'},'depends_on':[]}


def token(name,client='ci-client'):
    response=httpx.post(rbac.KEYCLOAK_ISSUER+'/protocol/openid-connect/token',data={'grant_type':'password','client_id':client,'username':name,'password':'synthetic-ci-password-only'},timeout=10)
    response.raise_for_status()
    return response.json()['access_token']


def headers(t,**extra): return {'Authorization':'Bearer '+t,**extra}


def tamper(t):
    a,b,c=t.split('.')
    payload=json.loads(base64.urlsafe_b64decode(b+'='*(-len(b)%4)))
    payload['tenant_id']='forged-tenant'
    new=base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip('=')
    return '.'.join((a,new,c))


def main():
    if os.getenv('GITHUB_ACTIONS')!='true': raise RuntimeError('Synthetic CI only')
    if not rbac.KEYCLOAK_ISSUER.startswith('http://127.0.0.1:') or os.getenv('HSAAI_PILOT_OPA_URL')!='http://127.0.0.1:8181': raise RuntimeError('Local isolated services required')
    checks=[]
    def check(name,condition):
        if not condition: raise AssertionError(name)
        checks.append(name);print('PASS:',name,flush=True)
    admin=token('ci-admin');user=token('ci-user');other=token('ci-other-admin')
    no_scope=token('ci-no-scope');wrong_client=token('ci-admin','ci-other');wrong_aud=token('ci-admin','ci-no-audience')
    verified=asyncio.run(sp.authenticate('Bearer '+admin))
    check('real signed Keycloak access token and explicit scope', verified['tenant_id']=='tenant-a' and verified['workspace_id']=='workspace-a' and 'hsaai_admin' in verified['roles'])
    engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    for model in (DepartmentAgent,AuditLog,AdvisoryPlanExecution): model.__table__.create(engine)
    sessions=sessionmaker(bind=engine)
    app=FastAPI();app.include_router(lr.router)
    try:
        with patch.object(et,'SessionLocal',sessions),TestClient(app) as client:
            def get(path,t=None,**extra): return client.get(BASE+path,headers=headers(t,**extra) if t else {})
            def post(path,payload,t): return client.post(BASE+path,json=payload,headers=headers(t))
            check('unauthenticated request rejected',get('tools').status_code==401)
            check('valid admin reaches real catalog',get('tools',admin).status_code==200)
            check('non-admin rejected by RBAC',get('tools',user).status_code==403)
            check('missing scope rejected',get('tools',no_scope).status_code==403)
            check('unexpected authorized party rejected',get('tools',wrong_client).status_code==401)
            check('wrong audience rejected',get('tools',wrong_aud).status_code==401)
            check('tampered signed claims rejected',get('tools',tamper(admin)).status_code==401)
            check('forged identity headers ignored',get('tools',admin,**{'X-Tenant-ID':'forged','X-Workspace-ID':'forged','X-User-ID':'forged'}).status_code==200)
            r=client.post(BASE+'orchestration/prepare',json={'steps':STEPS},headers=headers(admin,**{'X-Tenant-ID':'forged','X-Workspace-ID':'forged','X-User-ID':'forged'}))
            check('real token and OPA allow plan preparation',r.status_code==200)
            plan=r.json()['plan_id']
            with sessions() as db:
                row=db.query(AdvisoryPlanExecution).one()
                check('ledger uses signed scope and actor not headers',(row.tenant_id,row.workspace_id,row.actor)==('tenant-a','workspace-a',verified['sub']))
            check('same-scope other actor cannot access plan',get('orchestration/status/'+plan,other).status_code==404)
            check('OPA denies configured blocked tool before computation',post('tools/preview',{'tool_id':BLOCKED['tool_id'],'arguments':BLOCKED['arguments']},admin).status_code==403)
            check('OPA denies plan containing blocked tool',post('orchestration/prepare',{'steps':[BLOCKED]},admin).status_code==403)
            check('unregistered tool rejected',post('tools/preview',{'tool_id':'finance.pay_invoice','arguments':ARGS},admin).status_code==422)
            check('scope injection in request rejected',post('orchestration/prepare',{'steps':STEPS,'tenant_id':'forged'},admin).status_code==422)
            with patch.dict(os.environ,{'HSAAI_PILOT_OPA_URL':'http://127.0.0.1:1'}):
                check('OPA outage fails closed',get('tools',admin).status_code==503)
            with patch.object(rbac,'KEYCLOAK_JWKS_URL','http://127.0.0.1:1'):
                check('JWKS outage fails closed without fallback',get('tools',admin).status_code==503)
            with patch.dict(os.environ,{'HSAAI_UNIFIED_PILOT':'0'}):
                check('pilot disabled by configuration',get('tools',admin).status_code==503)
        url=os.environ['HSAAI_PILOT_OPA_URL']
        policy_url=url+'/v1/data/hsaai/unified_pilot/allow'
        base={'subject':{'sub':verified['sub'],'roles':verified['roles'],'tenant_id':'tenant-a','workspace_id':'workspace-a'},'resource':{'tenant_id':'tenant-a','workspace_id':'workspace-a'},'action':'tools.preview','mode':'read_only_pilot','tool':{'id':KEY,'agent':'finance'}}
        def decision(data):
            response=httpx.post(policy_url,json={'input':data},timeout=5);response.raise_for_status();return response.json()['result']
        check('real OPA permits exact registered tool',decision(base) is True)
        for field in ('tenant_id','workspace_id'):
            bad=copy.deepcopy(base);bad['resource'][field]='other'
            check('OPA denies mismatched '+field+' even for admin',decision(bad) is False)
        bad=copy.deepcopy(base);bad['tool']['agent']='hr'
        check('OPA denies mismatched agent and tool',decision(bad) is False)
        bad=copy.deepcopy(base);bad['action']='wire_transfer'
        check('OPA denies unknown write action',decision(bad) is False)
        bad=copy.deepcopy(base);bad['mode']='business_write'
        check('OPA denies business write mode',decision(bad) is False)
        check('OPA HTTP data mutation denied',httpx.put(url+'/v1/data/pilot_controls',json={},timeout=5).status_code in (401,403))
        check('OPA arbitrary data read denied',httpx.get(url+'/v1/data',timeout=5).status_code in (401,403))
        print(f'RESULT: live_security_checks={len(checks)} failures=0')
    finally: engine.dispose()

if __name__=='__main__': main()
