import os, unittest
from unittest.mock import MagicMock, patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from backend_core.db.models import DepartmentAgent
from backend_core.department_agents import router as dr
from backend_core.department_agents import service as ds
from backend_core.department_agents.schemas import AgentRouteRequest, DepartmentAgentUpdate
from backend_core.maturity_upgrade import router as mr
from backend_core.maturity_upgrade.agent_orchestration import AGENTS, agent_orchestrator
from backend_core.maturity_upgrade.schemas import AgentRouteRequest as MRequest
from backend_core import local_engine_router as lr

CLAIMS={'sub':'real-user','tenant_id':'a','workspace_id':'w','department':'finance','roles':['hsaai_admin']}
class TestSecurity(unittest.TestCase):
    def setUp(self):
        self.engine=create_engine('sqlite://'); DepartmentAgent.__table__.create(self.engine)
        self.db=sessionmaker(bind=self.engine)()
        self.db.add(DepartmentAgent(key='finance',name='Disabled Finance',department='finance',system_prompt='test',tenant_id='a',workspace_id='w',enabled=False,created_by='test',updated_by='test'))
        self.db.add(DepartmentAgent(key='legal',name='Other tenant',department='legal',system_prompt='test',tenant_id='b',workspace_id='w',enabled=True,created_by='test',updated_by='test'))
        self.db.commit()
    def tearDown(self): self.db.close(); self.engine.dispose()
    def test_disabled_not_resurrected(self): self.assertNotIn('finance',{a.key for a in ds.list_agents(self.db,'a','w')})
    def test_catalog_eight(self): self.assertEqual(set(AGENTS),{'hr','it','finance','legal','executive','procurement','operations','knowledge'})
    def test_empty_roles_denied(self):
        db=MagicMock(); payload=MRequest(message='ميزانية',roles=[])
        # ORM defaults are populated at flush in real DB; fake a valid audit id for return.
        out=agent_orchestrator.route(db,payload); self.assertEqual(out['permission_status'],'denied')
    def test_maturity_claims_override(self):
        payload=MRequest(message='ميزانية',roles=['hsaai_admin'],user_id='fake',tenant_id='b',workspace_id='other',department='fake')
        with patch.object(mr,'SessionLocal'),patch.object(mr.agent_orchestrator,'route') as route:
            mr.route_agent(payload,dict(CLAIMS,roles=['ai_user'])); arg=route.call_args.args[1]
            self.assertEqual((arg.roles,arg.user_id,arg.tenant_id,arg.workspace_id,arg.department),(['ai_user'],'real-user','a','w','finance'))
    def test_department_claims_override(self):
        payload=AgentRouteRequest(message='ميزانية',user_roles=['hsaai_admin'],tenant_id='b',workspace_id='other',department='fake')
        with patch.object(dr,'resolve_department_agent') as resolve:
            resolve.return_value=ds.ResolvedAgent('general','General','general','',[],[],0,'blocked')
            dr.route_message(payload,self.db,dict(CLAIMS,roles=['ai_user'])); args=resolve.call_args
            self.assertEqual(args.args[1]['roles'],['ai_user']); self.assertEqual(args.kwargs,{'tenant_id':'a','workspace_id':'w'}); self.assertEqual(args.args[1]['department'],'finance')
    def test_cross_tenant_update_delete(self):
        row=self.db.query(DepartmentAgent).filter_by(tenant_id='b').one()
        for f in (lambda:dr.update_agent(row.id,DepartmentAgentUpdate(name='bad'),self.db,CLAIMS),lambda:dr.delete_agent(row.id,self.db,CLAIMS)):
            with self.assertRaises(HTTPException) as cm: f()
            self.assertEqual(cm.exception.status_code,404)
    def test_pilot_off(self):
        with patch.dict(os.environ,{'HSAAI_UNIFIED_PILOT':'0'}):
            with self.assertRaises(HTTPException) as cm: lr.unified_plan(lr.UnifiedPlanRequest(message='test'),CLAIMS)
            self.assertEqual(cm.exception.status_code,503)
    def test_nonadmin(self):
        with patch.dict(os.environ,{'HSAAI_UNIFIED_PILOT':'1'}):
            with self.assertRaises(HTTPException) as cm: lr.unified_plan(lr.UnifiedPlanRequest(message='test'),dict(CLAIMS,roles=['ai_user']))
            self.assertEqual(cm.exception.status_code,403)
    def test_authenticated_api(self):
        app=FastAPI(); app.include_router(lr.router)
        async def verify(token):
            if token!='Bearer test': raise HTTPException(401,'test unauthenticated')
            return CLAIMS
        with patch('backend_core.security.sovereign_pilot.authenticate',verify),patch('backend_core.security.sovereign_pilot.authorize'),patch.dict(os.environ,{'HSAAI_UNIFIED_PILOT':'1'}),patch.object(lr,'SessionLocal') as session:
            # Real database scope behavior tested separately; endpoint uses existing catalog service.
            session.return_value.__enter__.return_value=None
            client=TestClient(app); endpoint='/v1/local-engines/unified/plan'; payload={'message':'تحليل الميزانية ومراجعة عقد'}
            self.assertEqual(client.post(endpoint,json=payload).status_code,401)
            res=client.post(endpoint,json=payload,headers={'Authorization':'Bearer test'})
            self.assertEqual(res.status_code,200,res.text); self.assertFalse(res.json()['executed']); self.assertEqual(len(res.json()['suggestions']),2)
