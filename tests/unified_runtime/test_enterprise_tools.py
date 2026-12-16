import os
import unittest
from unittest.mock import patch, MagicMock
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from backend_core.db.models import DepartmentAgent, AuditLog
from backend_core import enterprise_tools as et, local_engine_router as lr
from unified_runtime.runtime import Runtime, RuntimeUnavailable
from unified_runtime.tools import TOOLS, validate_tool

CLAIMS={'sub':'test-admin','tenant_id':'tenant-a','workspace_id':'finance-w','roles':['hsaai_admin']}
FIN={'budget':'100','actual':'120','kind':'expense','currency':'USD'}
KEY='finance.budget_variance'


class TestOriginalTools(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runtime=Runtime(os.environ['HSAAI_UNIFIED_BUNDLE'])

    def check_tool(self,key,args,field,expected):
        out=self.runtime.invoke_tool(key,args)
        self.assertIs(out['execute'],False)
        self.assertIs(out['requires_human_review'],True)
        self.assertNotIn('inputs',out)
        self.assertEqual((out if field=='net' else out['results'])[field],expected)

    def test_hr(self): self.check_tool('hr.payroll_preview',dict(base='١٠٠',additions='20',deductions='10'),'net','110')
    def test_it(self):
        out=self.runtime.invoke_tool('it.incident_cues',{'text':'critical production CVE-2025-12345 secret=not-for-output 192.0.2.1'})
        self.assertEqual(out['results'],{'stated_priority':'critical','environment':'production','cve_candidates':['CVE-2025-12345']})
        self.assertNotIn('not-for-output',str(out)); self.assertNotIn('192.0.2.1',str(out)); self.assertIs(out['execute'],False)
    def test_finance(self): self.check_tool(KEY,FIN,'variance','20.00')
    def test_procurement(self): self.check_tool('procurement.quotation_total',dict(quantity='2',unit_price='100',discount_pct='10',freight='5',nonrecoverable_tax='2',currency='USD'),'total','187.00')
    def test_legal(self): self.check_tool('legal.risk_score',dict(likelihood='3',impact='4',currency='USD'),'risk_score','12')
    def test_operations(self): self.check_tool('operations.reorder_point',dict(daily_demand='10',lead_time_days='5',safety_stock='15'),'reorder_point_units','65.00')
    def test_knowledge(self): self.check_tool('knowledge.citation_coverage',dict(claims_total='10',claims_with_citations='7'),'rate_pct','70.00')
    def test_executive(self): self.check_tool('executive.target_attainment',dict(actual='80',target='100'),'value','80.00')
    def test_undefined_ratio(self): self.check_tool('executive.target_attainment',dict(actual='80',target='0'),'value',None)
    def test_original_domain_validation(self):
        for tool,args in [('legal.risk_score',dict(likelihood='6',impact='4',currency='USD')),('knowledge.citation_coverage',dict(claims_total='10',claims_with_citations='11')),('hr.payroll_preview',dict(base='10',additions='0',deductions='20'))]:
            with self.subTest(tool=tool), self.assertRaises(ValueError): self.runtime.invoke_tool(tool,args)
    def test_strict_input_and_allowlist(self):
        for tool,args in [('../core',{}),('finance.pay_invoice',FIN),(KEY,dict(FIN,budget=True)),(KEY,dict(FIN,budget=1.1)),(KEY,dict(FIN,budget='NaN')),(KEY,dict(FIN,budget='1e3')),(KEY,dict(FIN,budget='9'*16)),(KEY,dict(FIN,currency='usd')),(KEY,dict(FIN,tenant_id='other')),(KEY,dict(FIN,kind='unknown')),('it.incident_cues',{'text':'x'*501})]:
            with self.subTest(tool=tool,args=args), self.assertRaises(ValueError): validate_tool(tool,args)
    def test_model_plan_never_invokes_tools(self):
        with patch.object(self.runtime,'invoke_tool') as invoke:
            out=self.runtime.plan('تحليل الميزانية ومراجعة عقد',allowed_agents={'finance','legal'})
            self.assertFalse(out['dispatch_allowed']); invoke.assert_not_called()
    def test_unsafe_worker_result(self):
        with patch.object(self.runtime,'_run',return_value={'execute':True,'requires_human_review':True}),self.assertRaises(RuntimeUnavailable):
            self.runtime.invoke_tool(KEY,FIN)


class TestToolAuthorization(unittest.TestCase):
    def setUp(self):
        policy=patch('backend_core.security.sovereign_pilot.authorize'); policy.start(); self.addCleanup(policy.stop)
        self.engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
        DepartmentAgent.__table__.create(self.engine); AuditLog.__table__.create(self.engine)
        self.sessions=sessionmaker(bind=self.engine)
        self.env=patch.dict(os.environ,{'HSAAI_UNIFIED_PILOT':'1','HSAAI_AGENT_TOOLS_PILOT':'1'})
        self.db_patch=patch.object(et,'SessionLocal',self.sessions)
        self.env.start(); self.db_patch.start()
        self.addCleanup(self.env.stop); self.addCleanup(self.db_patch.stop); self.addCleanup(self.engine.dispose)

    def add_disabled(self,tenant='tenant-a',workspace='finance-w'):
        with self.sessions() as db:
            db.add(DepartmentAgent(key='finance',name='Disabled Finance',department='finance',system_prompt='test',tenant_id=tenant,workspace_id=workspace,enabled=False,created_by='test',updated_by='test')); db.commit()

    def test_catalog(self): self.assertEqual({x['tool_id'] for x in et.catalog(CLAIMS)['tools']},set(TOOLS))
    def test_other_tenant_disabled_does_not_change_catalog(self):
        self.add_disabled('tenant-b')
        self.assertIn(KEY,{x['tool_id'] for x in et.catalog(CLAIMS)['tools']})
    def test_other_workspace_disabled_does_not_change_catalog(self):
        self.add_disabled('tenant-a','other-workspace')
        self.assertIn(KEY,{x['tool_id'] for x in et.catalog(CLAIMS)['tools']})
    def test_disabled_agent_never_called(self):
        self.add_disabled()
        self.assertNotIn(KEY,{x['tool_id'] for x in et.catalog(CLAIMS)['tools']})
        with patch.object(et,'Runtime') as runtime,self.assertRaises(et.ToolDenied): et.execute_preview(KEY,FIN,CLAIMS)
        runtime.assert_not_called()
    def test_scope_and_role(self):
        for changes in ({'roles':['ai_user']},{'roles':'hsaai_admin'},{'sub':''},{'tenant_id':None},{'tenant_id':'default'},{'workspace_id':'default'},{'workspace_id':'a'*65}):
            with self.subTest(changes=changes),patch.object(et,'Runtime') as runtime,self.assertRaises(et.ToolDenied):
                et.execute_preview(KEY,FIN,dict(CLAIMS,**changes))
                runtime.assert_not_called()
    def test_flags(self):
        for flag in ('HSAAI_UNIFIED_PILOT','HSAAI_AGENT_TOOLS_PILOT'):
            with patch.dict(os.environ,{flag:'0'}),self.assertRaises(et.ToolUnavailable): et.catalog(CLAIMS)
    def test_preview_and_real_audit(self):
        out=et.execute_preview(KEY,FIN,CLAIMS)
        self.assertEqual(out['result']['results']['variance'],'20.00'); self.assertTrue(out['audit_recorded']); self.assertFalse(out['business_action_executed']); self.assertFalse(out['dispatch_allowed'])
        with self.sessions() as db:
            row=db.query(AuditLog).one()
            self.assertEqual((row.actor,row.tenant_id,row.workspace_id,row.resource,row.action,row.detail,row.success),('test-admin','tenant-a','finance-w',KEY,'agent_tool_preview','completed',True))
            self.assertNotIn('120',row.detail)
    def test_audit_failure_fails_closed(self):
        with patch.object(et,'audit',side_effect=SQLAlchemyError('database down')),self.assertRaises(et.ToolUnavailable): et.execute_preview(KEY,FIN,CLAIMS)
    def test_runtime_error_audited_without_arguments(self):
        with patch.object(et,'Runtime',side_effect=RuntimeUnavailable('secret')),self.assertRaises(et.ToolUnavailable): et.execute_preview(KEY,FIN,CLAIMS)
        with self.sessions() as db:
            row=db.query(AuditLog).one(); self.assertEqual(row.detail,'runtime_unavailable'); self.assertFalse(row.success)
    def test_recheck_revocation(self):
        def disable(*args):
            self.add_disabled()
            return {'execute':False,'requires_human_review':True}
        with patch.object(et,'Runtime') as runtime:
            runtime.return_value.invoke_tool.side_effect=disable
            with self.assertRaises(et.ToolDenied): et.execute_preview(KEY,FIN,CLAIMS)
        with self.sessions() as db:
            row=db.query(AuditLog).one(); self.assertEqual(row.detail,'scope_changed'); self.assertFalse(row.success)
    def test_database_failure_before_runtime(self):
        with patch.object(et,'SessionLocal',side_effect=SQLAlchemyError('down')),patch.object(et,'Runtime') as runtime,self.assertRaises(et.ToolUnavailable): et.execute_preview(KEY,FIN,CLAIMS)
        runtime.assert_not_called()
    def test_authenticated_api(self):
        app=FastAPI(); app.include_router(lr.router)
        async def verify(token):
            if token=='Bearer admin': return CLAIMS
            if token=='Bearer user': return dict(CLAIMS,roles=['ai_user'])
            raise HTTPException(401,'unauthenticated')
        with patch('backend_core.security.sovereign_pilot.authenticate',verify),patch('backend_core.security.sovereign_pilot.authorize'):
            client=TestClient(app); endpoint='/v1/local-engines/unified/tools'; data={'tool_id':KEY,'arguments':FIN}; admin={'Authorization':'Bearer admin'}
            self.assertEqual(client.get(endpoint).status_code,401)
            self.assertEqual(client.get(endpoint,headers=admin).status_code,200)
            self.assertEqual(client.post(endpoint+'/preview',json=data,headers={'Authorization':'Bearer user'}).status_code,403)
            self.assertEqual(client.post(endpoint+'/preview',json=dict(data,tenant_id='other'),headers=admin).status_code,422)
            self.assertEqual(client.post(endpoint+'/preview',json=dict(data,arguments=dict(FIN,budget=True)),headers=admin).status_code,422)
            self.assertEqual(client.post(endpoint+'/preview',json=dict(data,tool_id='finance.pay_invoice'),headers=admin).status_code,422)
            result=client.post(endpoint+'/preview',json=data,headers=admin)
            self.assertEqual(result.status_code,200,result.text); self.assertFalse(result.json()['business_action_executed'])
    def test_semaphore_busy(self):
        payload=lr.ToolPreviewRequest(tool_id=KEY,arguments=FIN)
        self.assertTrue(lr._pilot_slots.acquire(blocking=False))
        try:
            with self.assertRaises(HTTPException) as cm: lr.tool_preview(payload,CLAIMS)
            self.assertEqual(cm.exception.status_code,429)
        finally: lr._pilot_slots.release()
