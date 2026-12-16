import asyncio
import json
import os
import time
import unittest
from unittest.mock import patch

import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from backend_core.security import sovereign_pilot as sp, rbac
from backend_core import enterprise_tools as et, advisory_orchestration as ao, local_engine_router as lr
from backend_core.db.models import DepartmentAgent, AuditLog, AdvisoryPlanExecution

KEY = 'finance.budget_variance'
ARGS = {'budget':'100','actual':'120','kind':'expense','currency':'USD'}
STEPS = [{'id':'a','tool_id':KEY,'arguments':ARGS,'depends_on':[]}]
FLAGS = {'HSAAI_UNIFIED_PILOT':'1','HSAAI_AGENT_TOOLS_PILOT':'1','HSAAI_ORCHESTRATION_PILOT':'1',
         'HSAAI_ORCHESTRATION_HMAC_KEY':'0123456789abcdef'*4,'HSAAI_PILOT_ALLOWED_CLIENTS':'ci-client'}

def claims(**changes):
    return dict({'sub':'actor-a','tenant_id':'tenant-a','workspace_id':'workspace-a','roles':['hsaai_admin'],
                 'exp':int(time.time())+300}, **changes)

class TestStrictJWT(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.private = rsa.generate_private_key(public_exponent=65537,key_size=2048)
        cls.jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(cls.private.public_key()))
        cls.jwk.update(kid='ci-key',use='sig',alg='RS256')
    def token(self, **changes):
        c=claims(iss=rbac.KEYCLOAK_ISSUER,aud=rbac.KEYCLOAK_AUDIENCE,azp='ci-client',typ='Bearer',
                 iat=int(time.time()),realm_access={'roles':['hsaai_admin']})
        c.update(changes)
        return jwt.encode(c,self.private,algorithm='RS256',headers={'kid':'ci-key'})
    def auth(self, token, *, keys=None, failure=False):
        def fetch(request):
            if failure: raise httpx.ConnectError('test unavailable',request=request)
            return httpx.Response(200,json={'keys':[self.jwk] if keys is None else keys})
        client=httpx.AsyncClient(transport=httpx.MockTransport(fetch))
        with patch.object(sp.httpx,'AsyncClient',return_value=client),patch.dict(os.environ,FLAGS),patch.object(rbac,'_verify_with_auth_service') as fallback:
            try: return asyncio.run(sp.authenticate('Bearer '+token))
            finally: fallback.assert_not_called()
    def reject(self, token, code=401, **kw):
        with self.assertRaises(HTTPException) as error: self.auth(token,**kw)
        self.assertEqual(error.exception.status_code,code)
    def test_valid_signed_token(self): self.assertEqual(self.auth(self.token())['roles'],['hsaai_admin'])
    def test_expired(self): self.reject(self.token(exp=int(time.time())-10))
    def test_future_iat(self): self.reject(self.token(iat=int(time.time())+60))
    def test_wrong_audience_even_if_legacy_optout(self):
        with patch.object(rbac,'VERIFY_KEYCLOAK_AUDIENCE',False): self.reject(self.token(aud='other'))
    def test_wrong_issuer(self): self.reject(self.token(iss='https://invalid.example'))
    def test_wrong_client(self): self.reject(self.token(azp='other'))
    def test_id_token(self): self.reject(self.token(typ='ID'))
    def test_no_scope(self): self.reject(self.token(tenant_id=None),403)
    def test_default_scope(self): self.reject(self.token(workspace_id='default'),403)
    def test_missing_jwk(self): self.reject(self.token(),keys=[])
    def test_duplicate_kid(self): self.reject(self.token(),keys=[self.jwk,self.jwk])
    def test_wrong_signature(self):
        other=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        raw=jwt.decode(self.token(),options={'verify_signature':False})
        self.reject(jwt.encode(raw,other,algorithm='RS256',headers={'kid':'ci-key'}))
    def test_idp_down_no_fallback(self): self.reject(self.token(),503,failure=True)
    def test_ignore_direct_role_claim(self):
        self.assertEqual(self.auth(self.token(realm_access={'roles':['ai_user']}))['roles'],['ai_user'])

class TestPolicyClient(unittest.TestCase):
    def decision(self, payload, fn, *, status=200):
        sent=[]
        def request(req):
            sent.append(json.loads(req.content))
            return httpx.Response(status,json=payload)
        client=httpx.Client(transport=httpx.MockTransport(request))
        with patch.object(sp.httpx,'Client',return_value=client): fn()
        return sent
    def test_allow_only_boolean_true(self):
        sent=self.decision({'result':True},lambda:sp.authorize(claims(secret='ignored'),'tools.preview',tool_id=KEY))
        self.assertEqual(sent[0]['input']['tool'],{'id':KEY,'agent':'finance'})
        self.assertNotIn('ignored',str(sent));self.assertNotIn('exp',str(sent))
    def test_policy_denial(self):
        with self.assertRaises(sp.PolicyDenied): self.decision({'result':False},lambda:sp.authorize(claims(),'plan'))
    def test_malformed_and_undefined_deny(self):
        for payload in ({},{'result':'true'},{'result':1},{'result':None},{'result':{'allow':True}}):
            with self.subTest(payload=payload),self.assertRaises(sp.PolicyUnavailable): self.decision(payload,lambda:sp.authorize(claims(),'plan'))
    def test_opa_http_error(self):
        with self.assertRaises(sp.PolicyUnavailable): self.decision({},lambda:sp.authorize(claims(),'plan'),status=503)
    def test_opa_connection_error(self):
        def fail(req): raise httpx.ConnectError('down',request=req)
        with patch.object(sp.httpx,'Client',return_value=httpx.Client(transport=httpx.MockTransport(fail))),self.assertRaises(sp.PolicyUnavailable): sp.authorize(claims(),'plan')
    def test_rbac_no_policy_call(self):
        with patch.object(sp.httpx,'Client') as client,self.assertRaises(sp.PolicyDenied):sp.authorize(claims(roles=['ai_user']),'plan')
        client.assert_not_called()
    def test_unknown_action_and_tool(self):
        for action,tool in [('wire_transfer',None),('tools.preview','finance.pay_invoice'),('plan',KEY)]:
            with self.subTest(action=action,tool=tool),patch.object(sp.httpx,'Client') as client,self.assertRaises(sp.PolicyDenied):sp.authorize(claims(),action,tool_id=tool)
            client.assert_not_called()
    def test_expiry_recheck(self):
        with patch.object(sp.httpx,'Client') as client,self.assertRaises(sp.PolicyDenied):sp.authorize(claims(exp=0),'tools.preview',tool_id=KEY)
        client.assert_not_called()

class TestPolicyEnforcement(unittest.TestCase):
    def setUp(self):
        self.engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
        for model in (DepartmentAgent,AuditLog,AdvisoryPlanExecution): model.__table__.create(self.engine)
        self.sessions=sessionmaker(bind=self.engine)
        for p in (patch.dict(os.environ,FLAGS),patch.object(et,'SessionLocal',self.sessions)):
            p.start();self.addCleanup(p.stop)
        self.addCleanup(self.engine.dispose)
    def test_tool_blocked_before_worker(self):
        with patch.object(sp,'authorize',side_effect=sp.PolicyDenied),patch.object(et,'Runtime') as runtime,self.assertRaises(et.ToolDenied):et.execute_preview(KEY,ARGS,claims())
        runtime.assert_not_called()
    def test_tool_policy_revoked_after_worker(self):
        with patch.object(sp,'authorize',side_effect=[None,sp.PolicyDenied()]),patch.object(et,'Runtime') as runtime,self.assertRaises(et.ToolDenied):et.execute_preview(KEY,ARGS,claims())
        runtime.return_value.invoke_tool.assert_called_once()
        with self.sessions() as db: self.assertEqual(db.query(AuditLog).one().detail,'policy_changed')
    def test_prepare_tool_denied_no_plan(self):
        with patch.object(sp,'authorize',side_effect=sp.PolicyDenied),self.assertRaises(et.ToolDenied):ao.prepare(STEPS,claims())
        with self.sessions() as db: self.assertEqual(db.query(AdvisoryPlanExecution).count(),0)
    def test_execute_policy_revoked_consumes_plan(self):
        with patch.object(sp,'authorize'):p=ao.prepare(STEPS,claims())
        with patch.object(sp,'authorize',side_effect=[None,sp.PolicyDenied()]),patch.object(et,'Runtime') as runtime,self.assertRaises(et.ToolDenied):ao.execute(p['plan_id'],p['steps'],True,claims())
        runtime.assert_not_called()
        self.assertEqual(ao.status(p['plan_id'],claims())['status'],'failed')
    def test_all_nine_routes_fail_closed(self):
        app=FastAPI();app.include_router(lr.router);client=TestClient(app)
        async def verify(token): return claims()
        paths=[('POST','plan',{'message':'test'}),('POST','knowledge/search',{'query':'test'}),('POST','knowledge/graph/search',{'query':'test'}),('GET','tools',None),('POST','tools/preview',{'tool_id':KEY,'arguments':ARGS}),('POST','orchestration/suggest',{'message':'test'}),('POST','orchestration/prepare',{'steps':STEPS}),('POST','orchestration/execute',{'steps':STEPS,'plan_id':'a'*32,'confirmed':True}),('GET','orchestration/status/'+'a'*32,None)]
        with patch.object(sp,'authenticate',verify),patch.object(sp,'authorize',side_effect=sp.PolicyUnavailable),patch.object(et,'Runtime') as runtime:
            for method,path,payload in paths:
                with self.subTest(path=path):
                    response=client.request(method,'/v1/local-engines/unified/'+path,json=payload)
                    self.assertEqual(response.status_code,503,response.text)
            runtime.assert_not_called()
