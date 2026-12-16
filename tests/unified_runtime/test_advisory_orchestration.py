import os
import unittest
from unittest.mock import patch
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from backend_core import advisory_orchestration as ao, enterprise_tools as et, local_engine_router as lr
from backend_core.db.models import AdvisoryPlanExecution as Ledger, DepartmentAgent, AuditLog
from unified_runtime.dag import normalize_steps, execute_steps, suggest_tools

CLAIMS={'sub':'admin-a','tenant_id':'tenant-a','workspace_id':'workspace-a','roles':['hsaai_admin']}
FLAGS={'HSAAI_UNIFIED_PILOT':'1','HSAAI_AGENT_TOOLS_PILOT':'1','HSAAI_ORCHESTRATION_PILOT':'1',
       'HSAAI_ORCHESTRATION_HMAC_KEY':'0123456789abcdef'*4} # Synthetic test key, never deployed.
FIN='finance.budget_variance'
LEGAL='legal.risk_score'
OPS='operations.reorder_point'

def step(sid,tool=FIN,deps=(),args=None):
    defaults={FIN:dict(budget='100',actual='120',kind='expense',currency='USD'),
              LEGAL:dict(likelihood='3',impact='4',currency='USD'),
              OPS:dict(daily_demand='10',lead_time_days='5',safety_stock='15')}
    return {'id':sid,'tool_id':tool,'arguments':args if args is not None else defaults[tool],'depends_on':list(deps)}

class TestDAG(unittest.TestCase):
    def test_stable_order(self):
        steps=[step('c',deps=['a','b']),step('b'),step('a')]
        self.assertEqual([s['id'] for s in normalize_steps(steps)],['a','b','c'])
        self.assertEqual(normalize_steps(steps),normalize_steps(steps[::-1]))
    def test_cycle(self):
        with self.assertRaises(ValueError): normalize_steps([step('a',deps=['b']),step('b',deps=['a'])])
    def test_self_dependency(self):
        with self.assertRaises(ValueError): normalize_steps([step('a',deps=['a'])])
    def test_unknown_dependency(self):
        with self.assertRaises(ValueError): normalize_steps([step('a',deps=['missing'])])
    def test_duplicate_ids(self):
        with self.assertRaises(ValueError): normalize_steps([step('a'),step('a')])
    def test_duplicate_dependencies(self):
        with self.assertRaises(ValueError): normalize_steps([step('a'),step('b',deps=['a','a'])])
    def test_limits_and_unknown_fields(self):
        for steps in ([],[step(str(i)) for i in range(5)],[dict(step('a'),tenant_id='b')],[step('../a')]):
            with self.subTest(steps=steps),self.assertRaises(ValueError): normalize_steps(steps)
    def test_forbid_tool_and_argument_inference(self):
        for raw in (dict(step('a'),tool_id='finance.pay'),step('a',args={'budget':'${other.value}' })):
            with self.assertRaises(ValueError): normalize_steps([raw])
    def test_dependency_failure_and_independent_branch(self):
        calls=[]
        def invoke(tool,args):
            calls.append(tool)
            if tool==FIN: raise ValueError('domain')
            return {'test':True}
        results,count=execute_steps(normalize_steps([step('a'),step('b',LEGAL,['a']),step('c',OPS)]),invoke)
        self.assertEqual(calls,[FIN,OPS]);self.assertEqual(count,1)
        self.assertEqual({r['id']:r['status'] for r in results},{'a':'invalid_arguments','b':'blocked_dependency','c':'completed'})

class TestOrchestration(unittest.TestCase):
    def setUp(self):
        policy=patch('backend_core.security.sovereign_pilot.authorize'); policy.start(); self.addCleanup(policy.stop)
        self.engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
        for model in (Ledger,DepartmentAgent,AuditLog): model.__table__.create(self.engine)
        self.sessions=sessionmaker(bind=self.engine)
        env=patch.dict(os.environ,FLAGS);env.start();self.addCleanup(env.stop)
        db=patch.object(et,'SessionLocal',self.sessions);db.start();self.addCleanup(db.stop)
        self.addCleanup(self.engine.dispose)
    def prepare(self,steps=None): return ao.prepare(steps or [step('a')],CLAIMS)
    def execute(self,p,steps=None,claims=CLAIMS,confirmed=True):
        return ao.execute(p['plan_id'],steps or p['steps'],confirmed,claims)
    def disable(self,key='finance'):
        with self.sessions() as db:
            db.add(DepartmentAgent(key=key,name='Disabled',department=key,system_prompt='test',tenant_id='tenant-a',workspace_id='workspace-a',enabled=False,created_by='test',updated_by='test'));db.commit()
    def test_real_neural_suggestion_no_arguments_or_execution(self):
        out=ao.suggest('تحليل انحراف الميزانية',CLAIMS)
        self.assertEqual([s['tool_id'] for s in out['suggestions']],[FIN])
        self.assertNotIn('arguments',out['suggestions'][0]);self.assertTrue(out['suggestions'][0]['arguments_required'])
        self.assertFalse(out['dispatch_allowed'])
        with self.sessions() as db: self.assertEqual(db.query(AuditLog).one().action,'advisory_tool_suggestions')
    def test_neural_abstention_unmapped_not_forced(self):
        out=ao.suggest('تحليل الميزانية ومراجعة عقد',CLAIMS)
        self.assertEqual([s['tool_id'] for s in out['suggestions']],[FIN]);self.assertGreaterEqual(out['unresolved_count'],1)
    def test_suggest_denied_agent_not_invoked(self):
        self.disable()
        from unified_runtime.runtime import Runtime
        with patch.object(Runtime,'infer',autospec=True,return_value={'tasks':[{}],'proposals':[{'agent':'fin','query':'budget'}]}) as call:
            out=ao.suggest('budget',CLAIMS)
        self.assertEqual(out['suggestions'],[]);self.assertEqual(call.call_count,1)
    def test_suggest_revocation_after_model(self):
        def revoke(*args):
            self.disable();return {'suggestions':[{'agent':'finance'}]}
        with patch.object(ao,'suggest_tools',side_effect=revoke),self.assertRaises(et.ToolDenied): ao.suggest('budget',CLAIMS)
    def test_suggestion_task_limit(self):
        from unittest.mock import MagicMock
        runtime=MagicMock();runtime.infer.return_value={'tasks':[{}]*5,'proposals':[]}
        with self.assertRaises(ValueError): suggest_tools(runtime,'test',{'finance'})
    def test_unexpected_worker_failure_consumes_plan(self):
        p=self.prepare()
        with patch.object(et,'execute_preview',side_effect=RuntimeError('sensitive')),self.assertRaises(et.ToolUnavailable): self.execute(p)
        self.assertEqual(ao.status(p['plan_id'],CLAIMS)['status'],'failed')
    def test_prepare_no_execution_no_payload_storage(self):
        with patch.object(et,'execute_preview') as invoke:
            p=self.prepare([step('a',args=dict(budget='123456789',actual='123456790',kind='expense',currency='USD'))]);invoke.assert_not_called()
        with self.sessions() as db:
            row=db.query(Ledger).one();self.assertEqual(row.status,'awaiting_confirmation');self.assertEqual(len(row.fingerprint),64)
            self.assertNotIn('123456789',str(row.__dict__));self.assertEqual(db.query(AuditLog).one().detail,'awaiting_confirmation')
        self.assertFalse(p['business_action_executed'])
    def test_real_multi_agent_original_tools(self):
        p=self.prepare([step('risk',LEGAL,['budget']),step('stock',OPS),step('budget')]);out=self.execute(p)
        self.assertEqual(out['status'],'completed');self.assertEqual(out['completed_count'],3);self.assertFalse(out['business_action_executed'])
        results={s['id']:s['preview']['result']['results'] for s in out['steps']}
        self.assertEqual(results['budget']['variance'],'20.00');self.assertEqual(results['risk']['risk_score'],'12');self.assertEqual(results['stock']['reorder_point_units'],'65.00')
        self.assertEqual(ao.status(p['plan_id'],CLAIMS)['status'],'completed')
        with self.sessions() as db:
            self.assertEqual(db.query(AuditLog).count(),6)
    def test_domain_failure_blocks_dependencies_but_not_independent(self):
        p=self.prepare([step('a',LEGAL,args=dict(likelihood='6',impact='4',currency='USD')),step('b',FIN,['a']),step('c',OPS)])
        out=self.execute(p);self.assertEqual(out['status'],'partial');self.assertEqual(out['completed_count'],1)
        self.assertEqual({s['id']:s['status'] for s in out['steps']},{'a':'invalid_arguments','b':'blocked_dependency','c':'completed'})
    def test_all_domain_invalid(self):
        p=self.prepare([step('a',LEGAL,args=dict(likelihood='6',impact='4',currency='USD'))]);self.assertEqual(self.execute(p)['status'],'failed')
    def test_replay_denied(self):
        p=self.prepare();self.execute(p)
        with patch.object(et,'execute_preview') as call,self.assertRaises(ao.PlanConflict): self.execute(p)
        call.assert_not_called()
    def test_changed_arguments_denied(self):
        p=self.prepare()
        with patch.object(et,'execute_preview') as call,self.assertRaises(ao.PlanConflict): self.execute(p,[step('a',args=dict(budget='100',actual='121',kind='expense',currency='USD'))])
        call.assert_not_called();self.assertEqual(ao.status(p['plan_id'],CLAIMS)['status'],'awaiting_confirmation')
    def test_changed_dependencies_denied(self):
        p=self.prepare([step('a'),step('b',OPS,['a'])])
        with self.assertRaises(ao.PlanConflict): self.execute(p,[step('a'),step('b',OPS)])
    def test_confirmation_required(self):
        p=self.prepare()
        for v in (False,1,'true',None):
            with self.subTest(v=v),self.assertRaises(ValueError): self.execute(p,confirmed=v)
    def test_expired(self):
        p=self.prepare()
        with patch.object(ao.time,'time',return_value=p['expires_at']):
            with self.assertRaises(ao.PlanConflict): self.execute(p)
            self.assertEqual(ao.status(p['plan_id'],CLAIMS)['status'],'expired')
    def test_identity_binding(self):
        p=self.prepare()
        for c in (dict(CLAIMS,sub='other'),dict(CLAIMS,tenant_id='b'),dict(CLAIMS,workspace_id='b')):
            with self.subTest(c=c),self.assertRaises(ao.PlanMissing): self.execute(p,claims=c)
            with self.assertRaises(ao.PlanMissing): ao.status(p['plan_id'],c)
    def test_flags_admin_and_key(self):
        for flag in ('HSAAI_ORCHESTRATION_PILOT','HSAAI_AGENT_TOOLS_PILOT','HSAAI_UNIFIED_PILOT','HSAAI_ORCHESTRATION_HMAC_KEY'):
            with patch.dict(os.environ,{flag:'0'}),self.assertRaises(et.ToolUnavailable): self.prepare()
        with self.assertRaises(et.ToolDenied): ao.prepare([step('a')],dict(CLAIMS,roles=['ai_user']))
    def test_key_rotation_rejects_old_confirmation(self):
        p=self.prepare()
        with patch.dict(os.environ,{'HSAAI_ORCHESTRATION_HMAC_KEY':'abcdef0123456789'*4}),self.assertRaises(ao.PlanConflict): self.execute(p)
    def test_disabled_before_confirmation(self):
        p=self.prepare();self.disable()
        with patch.object(et,'execute_preview') as call,self.assertRaises(et.ToolDenied): self.execute(p)
        call.assert_not_called()
    def test_disabled_before_preparation(self):
        self.disable()
        with self.assertRaises(et.ToolDenied): self.prepare()
    def test_revoked_during_plan_suppresses_results(self):
        p=self.prepare()
        def revoke(*args): self.disable();return {'result':{'private':'not returned'}}
        with patch.object(et,'execute_preview',side_effect=revoke),self.assertRaises(et.ToolDenied): self.execute(p)
        self.assertEqual(ao.status(p['plan_id'],CLAIMS)['status'],'failed')
    def test_infrastructure_failure_stops_remaining(self):
        p=self.prepare([step('a'),step('b',OPS)])
        with patch.object(et,'execute_preview',side_effect=et.ToolUnavailable('failure')) as call,self.assertRaises(et.ToolUnavailable): self.execute(p)
        self.assertEqual(call.call_count,1);self.assertEqual(ao.status(p['plan_id'],CLAIMS)['status'],'failed')
        with self.assertRaises(ao.PlanConflict): self.execute(p)
    def test_claim_audit_failure_no_execution(self):
        p=self.prepare()
        with patch.object(ao,'_audit',side_effect=SQLAlchemyError('down')),patch.object(et,'execute_preview') as call,self.assertRaises(et.ToolUnavailable): self.execute(p)
        call.assert_not_called();self.assertEqual(ao.status(p['plan_id'],CLAIMS)['status'],'awaiting_confirmation')
    def test_final_audit_failure_no_result(self):
        p=self.prepare();original=ao._audit
        def fail(db,scope,plan_id,status):
            if status=='completed': raise SQLAlchemyError('down')
            original(db,scope,plan_id,status)
        with patch.object(ao,'_audit',side_effect=fail),self.assertRaises(et.ToolUnavailable): self.execute(p)
        self.assertEqual(ao.status(p['plan_id'],CLAIMS)['status'],'failed')
        with self.assertRaises(ao.PlanConflict): self.execute(p)
    def test_running_consumed_after_interruption(self):
        p=self.prepare();ao._claim(p['plan_id'],ao._identity(CLAIMS),p['steps'],CLAIMS)
        with patch.object(et,'execute_preview') as call,self.assertRaises(ao.PlanConflict): self.execute(p)
        call.assert_not_called();self.assertEqual(ao.status(p['plan_id'],CLAIMS)['status'],'running')
    def test_authenticated_api(self):
        app=FastAPI();app.include_router(lr.router)
        async def verify(token):
            if token!='Bearer test': raise HTTPException(401,'Unauthenticated')
            return CLAIMS
        base='/v1/local-engines/unified/orchestration/'
        with patch('backend_core.security.sovereign_pilot.authenticate',verify),patch('backend_core.security.sovereign_pilot.authorize'):
            client=TestClient(app);h={'Authorization':'Bearer test'}
            self.assertEqual(client.post(base+'prepare',json={'steps':[step('a')]}).status_code,401)
            self.assertEqual(client.post(base+'prepare',json={'steps':[step('a')],'tenant_id':'b'},headers=h).status_code,422)
            res=client.post(base+'prepare',json={'steps':[step('a')]},headers=h);self.assertEqual(res.status_code,200,res.text);p=res.json()
            payload={'plan_id':p['plan_id'],'steps':p['steps'],'confirmed':1}
            self.assertEqual(client.post(base+'execute',json=payload,headers=h).status_code,422)
            payload['confirmed']=True
            res=client.post(base+'execute',json=payload,headers=h);self.assertEqual(res.status_code,200,res.text)
            self.assertEqual(client.post(base+'execute',json=payload,headers=h).status_code,409)
            res=client.get(base+'status/'+p['plan_id'],headers=h);self.assertEqual(res.json()['status'],'completed')
