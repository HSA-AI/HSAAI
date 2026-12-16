import json
import os
import unittest
from unittest.mock import Mock, patch
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from backend_core import pulse_graph as pg, pulse_enterprise as pe, local_engine_router as lr
from unified_runtime.runtime import Runtime
from test_pulse_enterprise import CLAIMS, TOKEN, DOC, chunk, restricted

OTHER = '00000000-0000-4000-8000-000000000002'
THIRD = '00000000-0000-4000-8000-000000000003'


def pair(a,b):
    a,b=sorted((a,b)); return {'left_key':a,'right_key':b}


class TestGraphScores(unittest.TestCase):
    def test_content_bound_key(self):
        self.assertEqual(pg.evidence_key(chunk()),pg.evidence_key(chunk()))
        for c in (chunk(1),chunk(text='changed'),chunk(doc_id=OTHER)):
            self.assertNotEqual(pg.evidence_key(chunk()),pg.evidence_key(c))
    def test_bounded_degree_and_deduplication(self):
        rows=[chunk(0),chunk(1),chunk(2)]
        a,b,c=map(pg.evidence_key,rows)
        with patch.object(pg,'_read_edges',return_value=[pair(a,b),pair(a,b),pair(a,c)]) as read:
            self.assertEqual(pg.graph_scores(rows,CLAIMS),[1,.5,.5])
            self.assertEqual(read.call_args.args,([a,b,c],CLAIMS))
    def test_unbound_or_malformed_result_denied(self):
        a,b=map(pg.evidence_key,[chunk(),chunk(1)])
        for rows in ([pair(a,'0'*64)],[pair(a,a)],[dict(pair(a,b),text='secret')],[pair(a,b)]*67,{},[{'left_key':[],'right_key':b}]):
            with self.subTest(rows=str(rows)[:80]),patch.object(pg,'_read_edges',return_value=rows):
                with self.assertRaises(pg.GraphUnavailable):pg.graph_scores([chunk(),chunk(1)],CLAIMS)
    def test_missing_scope_and_duplicates(self):
        with self.assertRaises(ValueError):pg.graph_scores([chunk()],{'sub':'x','roles':[]})
        with self.assertRaises(pg.GraphUnavailable):pg.graph_scores([chunk(),chunk()],CLAIMS)
    def test_one_candidate_no_graph_call(self):
        with patch.object(pg,'_read_edges') as read:
            self.assertEqual(pg.graph_scores([chunk()],CLAIMS),[0]);read.assert_not_called()
    def test_graph_config_guards(self):
        for uri in ('bolt://example.com:7687','bolt://neo4j:7687','bolt+s://x@neo4j:7687','bolt://localhost:1234','bolt://localhost:7687?bad=1'):
            with patch.dict(os.environ,{'HSAAI_PULSE_GRAPH_URI':uri,'HSAAI_PULSE_GRAPH_USER':'read','HSAAI_PULSE_GRAPH_PASSWORD':'test'}):
                with self.assertRaises(pg.GraphUnavailable):pg._config()
        with patch.dict(os.environ,{'HSAAI_PULSE_GRAPH_URI':'bolt+s://neo4j:7687','HSAAI_PULSE_GRAPH_USER':'read','HSAAI_PULSE_GRAPH_PASSWORD':'test'}):
            self.assertEqual(pg._config()[:2],('bolt+s://neo4j:7687','read'))
    def test_static_query(self):
        self.assertNotIn('CREATE',pg.CYPHER);self.assertNotIn('MERGE',pg.CYPHER)
        for token in ('$keys','$tenant','$workspace','$roles','$subject','r.source_key','all(x IN [a,r,b]'):
            self.assertIn(token,pg.CYPHER)


class TestGraphIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.runtime=Runtime(os.environ['HSAAI_UNIFIED_BUNDLE'])
    def search(self,rows,graph_values=None,metadata=None,runtime=None,top_k=3,graph=True):
        calls=[]
        def handler(req):
            self.assertEqual(req.headers['authorization'],TOKEN)
            if req.method=='POST':return httpx.Response(200,json={'results':rows})
            doc=req.url.path.rsplit('/',1)[-1];calls.append(doc)
            return metadata(doc,calls) if metadata else httpx.Response(200,json=chunk(doc_id=doc))
        original=httpx.Client
        with patch.object(pe.httpx,'Client',side_effect=lambda **kw:original(transport=httpx.MockTransport(handler),**kw)),patch.dict(os.environ,{'RAG_ENGINE_URL':'http://rag_engine:8030'}):
            if graph_values is None:return pe.search_evidence('سياسة الإجازات',top_k,CLAIMS,TOKEN,runtime or self.runtime,graph=graph)
            with patch.object(pe,'graph_scores',side_effect=graph_values):return pe.search_evidence('سياسة الإجازات',top_k,CLAIMS,TOKEN,runtime or self.runtime,graph=graph)
    def test_real_neural_and_graph_fusion(self):
        rows=[chunk(0),chunk(1),chunk(2,text='جرد المخزون'),chunk(3,tenant_id='other'),chunk(4,acl=restricted())]
        def read(keys,claims):
            self.assertEqual(set(keys),{pg.evidence_key(rows[0]),pg.evidence_key(rows[1])});self.assertEqual(claims,CLAIMS)
            return [pair(*keys)]
        with patch.object(pg,'_read_edges',side_effect=read) as call:
            out=self.search(rows);call.assert_called_once()
        self.assertTrue(out['graph_used']);self.assertFalse(out['generated']);self.assertFalse(out['verified_facts'])
        self.assertEqual({r['chunk_index'] for r in out['results']},{0,1})
        self.assertTrue(all(r['graph_score']==1 for r in out['results']))
    def test_graph_only_reranks_lexically_eligible(self):
        r=Mock();r.rank_evidence.return_value={'scores':[{'index':0,'semantic':.6,'lexical':.5},{'index':1,'semantic':.55,'lexical':.5},{'index':2,'semantic':.9,'lexical':0}]}
        def graph(rows,claims):self.assertEqual([c['chunk_index'] for c in rows],[0,1]);return [0,1]
        out=self.search([chunk(),chunk(1),chunk(2)],graph,runtime=r)
        self.assertEqual([x['chunk_index'] for x in out['results']],[1,0])
        self.assertAlmostEqual(out['results'][0]['score'],.9*(.75*.55+.25*.5)+.1,places=6)
    def test_graph_revocation_before_call(self):
        def md(doc,calls):return httpx.Response(404) if calls.count(doc)>1 else httpx.Response(200,json=chunk(doc_id=doc))
        with patch.object(pe,'graph_scores') as score:
            with self.assertRaises(pe.EvidenceUnavailable):self.search([chunk(),chunk(doc_id=OTHER)],metadata=md)
            score.assert_not_called()
    def test_graph_revocation_after_call_even_unselected(self):
        def md(doc,calls):return httpx.Response(404) if doc==OTHER and calls.count(doc)>2 else httpx.Response(200,json=chunk(doc_id=doc))
        with self.assertRaises(pe.EvidenceUnavailable):self.search([chunk(),chunk(doc_id=OTHER)],lambda *args:[1,1],metadata=md,top_k=1)
    def test_graph_failure_no_silent_fallback(self):
        with self.assertRaises(pe.EvidenceUnavailable):self.search([chunk(),chunk(1)],pg.GraphUnavailable('offline'))
    def test_invalid_graph_scores(self):
        for values in ([float('nan'),0],[1],[-1,0],[True,0]):
            with self.assertRaises(pe.EvidenceUnavailable):self.search([chunk(),chunk(1)],lambda *args:values)
    def test_empty_graph_preserves_rank(self):
        with patch.object(pg,'_read_edges',return_value=[]):out=self.search([chunk(),chunk(1)])
        prior=self.search([chunk(),chunk(1)],graph=False)
        self.assertFalse(out['graph_used']);self.assertEqual([r['score'] for r in out['results']],[r['score'] for r in prior['results']])
    def test_api_guard(self):
        app=FastAPI();app.include_router(lr.router);client=TestClient(app)
        async def verify(auth):
            if auth==TOKEN:return CLAIMS
            if auth=='Bearer user':return dict(CLAIMS,roles=['ai_user'])
            raise HTTPException(401,'test unauthenticated')
        endpoint='/v1/local-engines/unified/knowledge/graph/search';headers={'Authorization':TOKEN}
        with patch('backend_core.security.sovereign_pilot.authenticate',verify),patch('backend_core.security.sovereign_pilot.authorize'),patch.dict(os.environ,{'HSAAI_UNIFIED_PILOT':'1','HSAAI_PULSE_RAG_PILOT':'1','HSAAI_PULSE_GRAPH_PILOT':'1'}),patch.object(lr,'search_evidence',return_value={'status':'no_evidence'}) as search:
            self.assertEqual(client.post(endpoint,json={'query':'q'}).status_code,401)
            self.assertEqual(client.post(endpoint,json={'query':'q'},headers={'Authorization':'Bearer user'}).status_code,403)
            for key in ('tenant_id','graph_nodes','cypher','roles'):
                self.assertEqual(client.post(endpoint,json={'query':'q',key:'x'},headers=headers).status_code,422)
            self.assertEqual(client.post(endpoint,json={'query':'q'},headers=headers).status_code,200)
            self.assertEqual(search.call_args.kwargs,{'graph':True});self.assertEqual(search.call_count,1)
            with patch.dict(os.environ,{'HSAAI_PULSE_GRAPH_PILOT':'0'}):self.assertEqual(client.post(endpoint,json={'query':'q'},headers=headers).status_code,503)
