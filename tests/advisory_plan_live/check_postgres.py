"""Isolated PostgreSQL test of revision 0010 and the actual plan claim path.
Synthetic fixtures only. Does not run the complete historical migration chain.
"""
import importlib.util
import os
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from threading import Barrier
from unittest.mock import patch
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from backend_core import advisory_orchestration as ao, enterprise_tools as et
from backend_core.db.models import DepartmentAgent, AuditLog
from common.security.request_policy import tenant_context, workspace_context

CLAIMS={'sub':'ci-admin','tenant_id':'tenant-a','workspace_id':'workspace-a','roles':['hsaai_admin'],'exp':int(time.time())+900}
STEPS=[{'id':'budget','tool_id':'finance.budget_variance','arguments':{'budget':'100','actual':'120','kind':'expense','currency':'USD'},'depends_on':[]}]

@contextmanager
def scope(tenant,workspace):
    t=tenant_context.set(tenant);w=workspace_context.set(workspace)
    try: yield
    finally: workspace_context.reset(w);tenant_context.reset(t)


def main():
    # Refuse accidental execution against a production DB. CI runner only.
    if os.getenv('GITHUB_ACTIONS')!='true': raise RuntimeError('Synthetic GitHub runner required')
    owner=create_engine('postgresql+psycopg2://postgres:ci-only-postgres@127.0.0.1:5432/hsaai_advisory_ci')
    app=create_engine('postgresql+psycopg2://hsaai_app:ci-only-app@127.0.0.1:5432/hsaai_advisory_ci')
    checks=[]
    def check(name,condition):
        if not condition: raise AssertionError(name)
        checks.append(name);print('PASS:',name,flush=True)
    try:
        with owner.begin() as conn:
            conn.execute(text("CREATE ROLE hsaai_app LOGIN PASSWORD 'ci-only-app' NOSUPERUSER NOBYPASSRLS"))
            for model in (DepartmentAgent,AuditLog): model.__table__.create(conn)
            conn.execute(text('GRANT USAGE ON SCHEMA public TO hsaai_app'))
            conn.execute(text('GRANT SELECT ON department_agents TO hsaai_app'))
            conn.execute(text('GRANT SELECT, INSERT ON audit_logs TO hsaai_app'))
            conn.execute(text('GRANT USAGE, SELECT ON SEQUENCE audit_logs_id_seq TO hsaai_app'))
            path=Path(__file__).resolve().parents[2]/'alembic/versions/0010_advisory_plan_ledger.py'
            spec=importlib.util.spec_from_file_location('ledger_revision',path);revision=importlib.util.module_from_spec(spec);spec.loader.exec_module(revision)
            revision.op=Operations(MigrationContext.configure(conn));revision.upgrade()
            check('migration creates forced RLS',conn.execute(text("SELECT relrowsecurity AND relforcerowsecurity FROM pg_class WHERE oid='advisory_plan_executions'::regclass")).scalar() is True)
        sessions=sessionmaker(bind=app)
        with patch.object(et,'SessionLocal',sessions):
            with scope('tenant-a','workspace-a'):
                p=ao.prepare(STEPS,CLAIMS)
                check('non-superuser can create authorized plan',ao.status(p['plan_id'],CLAIMS)['status']=='awaiting_confirmation')
                with sessions() as db:
                    check('runtime role cannot bypass RLS',db.execute(text('SELECT NOT (rolsuper OR rolbypassrls) FROM pg_roles WHERE rolname=current_user')).scalar() is True)
                    check('runtime role cannot delete consumed ledger',db.execute(text("SELECT NOT has_table_privilege(current_user, 'advisory_plan_executions', 'DELETE')")).scalar() is True)
            for name,tenant,workspace in [('other tenant','tenant-b','workspace-a'),('other workspace','tenant-a','workspace-b'),('missing scope',None,None)]:
                with scope(tenant,workspace),sessions() as db:
                    check(name+' cannot read ledger',db.execute(text('SELECT count(*) FROM advisory_plan_executions')).scalar()==0)
                    check(name+' cannot update ledger',db.execute(text("UPDATE advisory_plan_executions SET status='completed'")).rowcount==0)
            with scope('tenant-b','workspace-a'),sessions() as db:
                try:
                    db.execute(text("INSERT INTO advisory_plan_executions(plan_id,tenant_id,workspace_id,actor,fingerprint,expires_at,status,step_count,completed_count) VALUES ('invalid','tenant-a','workspace-a','ci-admin','x',0,'running',1,0)"));db.commit()
                except SQLAlchemyError: db.rollback();check('RLS rejects forged scope insert',True)
                else: raise AssertionError('RLS accepted forged scope insert')
            barrier=Barrier(2);original=ao._authorize
            def synchronized_authorize(db,s,c,o,action):
                original(db,s,c,o,action);barrier.wait(timeout=15)
            def claim():
                with scope('tenant-a','workspace-a'):
                    try:
                        ao._claim(p['plan_id'],ao._identity(CLAIMS),p['steps'],CLAIMS);return 'claimed'
                    except ao.PlanConflict: return 'conflict'
            with patch.object(ao,'_authorize',side_effect=synchronized_authorize),ThreadPoolExecutor(max_workers=2) as pool:
                futures=[pool.submit(claim) for _ in range(2)]
                outcomes=[f.result(timeout=40) for f in futures]
            check('two concurrent requests: exactly one claim',sorted(outcomes)==['claimed','conflict'])
            with scope('tenant-a','workspace-a'):
                check('claim committed to durable ledger',ao.status(p['plan_id'],CLAIMS)['status']=='running')
                with sessions() as db:
                    check('only one running audit event',db.execute(text("SELECT count(*) FROM audit_logs WHERE resource=:id AND detail='running'"),{'id':p['plan_id']}).scalar()==1)
                ao._finish(p['plan_id'],ao._identity(CLAIMS),'completed',1,claims=CLAIMS,ordered=p['steps'])
                check('finalization persists completion',ao.status(p['plan_id'],CLAIMS)['completed_count']==1)
                try: ao._claim(p['plan_id'],ao._identity(CLAIMS),p['steps'],CLAIMS)
                except ao.PlanConflict: check('consumed plan cannot be replayed',True)
                else: raise AssertionError('Replay succeeded')
                try: ao.status(p['plan_id'],dict(CLAIMS,sub='other'))
                except ao.PlanMissing: check('same-scope actor cannot read another actor plan',True)
                else: raise AssertionError('Actor isolation failed')
        print(f'RESULT: live_postgres_checks={len(checks)} failures=0')
    finally:
        app.dispose();owner.dispose()

if __name__=='__main__': main()
