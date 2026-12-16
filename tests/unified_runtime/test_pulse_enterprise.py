import os, unittest
from unittest.mock import patch, Mock
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from backend_core import local_engine_router as lr
from backend_core import pulse_enterprise as pe
from unified_runtime.runtime import Runtime, RuntimeUnavailable
CLAIMS={'sub':'user-a','tenant_id':'a','workspace_id':'w','roles':['hsaai_admin']}
DOC='00000000-0000-4000-8000-000000000001'
TOKEN='Bearer test-only'
def chunk(index=0,text='سياسة الإجازات السنوية للموظفين',**kw):
    return dict({'tenant_id':'a','workspace_id':'w','doc_id':DOC,'chunk_index':index,'point_type':'chunk','text':text,'classification':'internal','deleted':False,'acl':{'tenant_id':'a','workspace_id':'w','visibility':'workspace','allowed_roles':[],'allowed_users':[]}},**kw)
def restricted(**kw):
    return dict({'tenant_id':'a','workspace_id':'w','visibility':'restricted','allowed_roles':['finance_only'],'allowed_users':[]},**kw)
class TestPulseEnterprise(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.runtime=Runtime(os.environ['HSAAI_UNIFIED_BUNDLE'])
    def search(self,rows,metadata=None,runtime=None,top_k=3):
        def handler(req):
            self.assertEqual(req.headers.get('authorization'),TOKEN)
            if req.method=='POST':
                self.assertEqual(req.url.path,'/v1/search')
                import json
                self.assertEqual(set(json.loads(req.content)),{'query','top_k','mode'})
                return httpx.Response(200,json={'results':rows})
            return metadata() if metadata else httpx.Response(200,json=chunk())
        original=httpx.Client
        with patch.object(pe.httpx,'Client',side_effect=lambda **kw:original(transport=httpx.MockTransport(handler),**kw)),patch.dict(os.environ,{'RAG_ENGINE_URL':'http://rag_engine:8030'}):
            return pe.search_evidence('سياسة الإجازات',top_k,CLAIMS,TOKEN,runtime or self.runtime)
    def test_real_rank(self):
        out=self.search([chunk(0,'إجراءات جرد المخزون'),chunk(1)])
        self.assertEqual(out['status'],'evidence_candidates');self.assertFalse(out['generated']);self.assertEqual([r['chunk_index'] for r in out['results']],[1]);self.assertGreater(out['results'][0]['lexical_score'],0)
    def test_cross_scope_acl(self):
        denied=[chunk(1,tenant_id='b'),chunk(2,workspace_id='z'),chunk(3,acl=restricted()),chunk(4,acl={}),chunk(5,classification='confidential'),chunk(6,deleted=True),chunk(7,acl=restricted(visibility='public'))]
        with patch.object(self.runtime,'rank_evidence',wraps=self.runtime.rank_evidence) as rank:
            out=self.search(denied+[chunk()]);self.assertEqual(rank.call_args.args[1],[chunk()['text']]);self.assertEqual(len(out['results']),1)
    def test_metadata_denied(self):
        with patch.object(self.runtime,'rank_evidence') as rank:
            out=self.search([chunk()],lambda:httpx.Response(200,json=chunk(acl=restricted())))
            rank.assert_not_called();self.assertEqual(out['status'],'no_evidence')
    def test_revoked_after_rank(self):
        calls=[]
        def metadata():
            calls.append(1);return httpx.Response(200,json=chunk()) if len(calls)==1 else httpx.Response(404)
        self.assertEqual(self.search([chunk()],metadata)['results'],[]);self.assertEqual(len(calls),2)
    def test_metadata_failure(self):
        with self.assertRaises(pe.EvidenceUnavailable):self.search([chunk()],lambda:httpx.Response(503))
    def test_no_candidates(self):
        with patch.object(self.runtime,'rank_evidence') as rank:
            self.assertEqual(self.search([])['status'],'no_evidence');rank.assert_not_called()
    def test_duplicate_topk(self):
        self.assertEqual(len(self.search([chunk(),chunk(),chunk(1)],top_k=1)['results']),1)
    def test_invalid_worker_output(self):
        r=Mock();r.rank_evidence.return_value={'scores':[{'index':99,'semantic':1,'lexical':1}]}
        with self.assertRaises(RuntimeUnavailable):self.search([chunk()],runtime=r)
    def test_missing_scope(self):
        with self.assertRaises(ValueError):pe.search_evidence('q',1,{'sub':'x','roles':[]},TOKEN,self.runtime)
    def test_external_url(self):
        with patch.dict(os.environ,{'RAG_ENGINE_URL':'https://example.org'}):
            with self.assertRaises(pe.EvidenceUnavailable):pe.search_evidence('q',1,CLAIMS,TOKEN,self.runtime)
    def test_bounds(self):
        for texts in ([],['a']*13,['x'*6001]):
            with self.assertRaises(ValueError):self.runtime.rank_evidence('q',texts)
    def test_api_permissions(self):
        app=FastAPI();app.include_router(lr.router)
        async def verify(auth):
            if auth==TOKEN:return CLAIMS
            if auth=='Bearer user':return dict(CLAIMS,roles=['ai_user'])
            raise HTTPException(401,'test unauthenticated')
        endpoint='/v1/local-engines/unified/knowledge/search';client=TestClient(app);headers={'Authorization':TOKEN}
        with patch('backend_core.security.sovereign_pilot.authenticate',verify),patch('backend_core.security.sovereign_pilot.authorize'),patch.dict(os.environ,{'HSAAI_UNIFIED_PILOT':'1','HSAAI_PULSE_RAG_PILOT':'1'}),patch.object(lr,'search_evidence',return_value={'status':'no_evidence'}) as search:
            self.assertEqual(client.post(endpoint,json={'query':'q'}).status_code,401)
            self.assertEqual(client.post(endpoint,json={'query':'q'},headers={'Authorization':'Bearer user'}).status_code,403)
            self.assertEqual(client.post(endpoint,json={'query':'q','tenant_id':'b'},headers=headers).status_code,422)
            self.assertEqual(client.post(endpoint,json={'query':'q','candidates':['secret']},headers=headers).status_code,422)
            self.assertEqual(client.post(endpoint,json={'query':'q'},headers=headers).status_code,200)
            self.assertEqual(search.call_args.args[2:4],(CLAIMS,TOKEN));self.assertEqual(search.call_count,1)
            with patch.dict(os.environ,{'HSAAI_PULSE_RAG_PILOT':'0'}):self.assertEqual(client.post(endpoint,json={'query':'q'},headers=headers).status_code,503)
