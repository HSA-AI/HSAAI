"""Disposable integration fixture: real router, DB, models, OPA, Keycloak and Neo4j.
Only the RAG document/search upstream and database bootstrap are synthetic.
Never import in production. No test token or private weights in evidence artifacts.
"""
import importlib.util
import os
import time
from pathlib import Path

if (os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('HSAAI_E2E_FIXTURE') != '1'
    or os.environ.get('DATABASE_URL') != 'postgresql+psycopg2://hsaai_app:ci-only-app@127.0.0.1:5432/hsaai_advisory_ci'
    or os.environ.get('KEYCLOAK_ISSUER') != 'http://127.0.0.1:8080/realms/hsaai-pilot-ci'
    or os.environ.get('HSAAI_PILOT_OPA_URL') != 'http://127.0.0.1:8181'
    or os.environ.get('RAG_ENGINE_URL') != 'http://127.0.0.1:8000'
    or os.environ.get('HSAAI_PULSE_GRAPH_URI') != 'bolt://127.0.0.1:7687'):
    raise RuntimeError('Disposable runner only')

from alembic.migration import MigrationContext
from alembic.operations import Operations
from fastapi import FastAPI, Header, HTTPException
from neo4j import GraphDatabase
from sqlalchemy import create_engine, text
from backend_core import local_engine_router as lr
from backend_core.db.models import DepartmentAgent, AuditLog
from backend_core.security.sovereign_pilot import authenticate
from backend_core.pulse_graph import evidence_key

SCOPE = {'tenant_id': 'tenant-a', 'workspace_id': 'workspace-a'}
DOCS = [
    {'doc_id':'00000000-0000-4000-8000-000000000001','text':'سياسة الإجازات السنوية للموظفين'},
    {'doc_id':'00000000-0000-4000-8000-000000000002','text':'إجراءات طلب الإجازات السنوية'},
    {'doc_id':'00000000-0000-4000-8000-000000000003','text':'سياسة الإجازات FOREIGN-SCOPE-CANARY'},
]

def row(i):
    scope = dict(SCOPE) if i < 2 else dict(SCOPE, tenant_id='tenant-b')
    return dict(DOCS[i], **scope, chunk_index=0, point_type='chunk', classification='internal', deleted=False,
                acl=dict(scope, visibility='workspace', allowed_roles=[], allowed_users=[]))


def bootstrap():
    owner = create_engine('postgresql+psycopg2://postgres:ci-only-postgres@127.0.0.1:5432/hsaai_advisory_ci')
    try:
        with owner.begin() as conn:
            conn.execute(text("CREATE ROLE hsaai_app LOGIN PASSWORD 'ci-only-app' NOSUPERUSER NOBYPASSRLS"))
            for model in (DepartmentAgent, AuditLog): model.__table__.create(conn)
            for sql in ('GRANT USAGE ON SCHEMA public TO hsaai_app', 'GRANT SELECT ON department_agents TO hsaai_app',
                        'GRANT SELECT, INSERT ON audit_logs TO hsaai_app', 'GRANT USAGE, SELECT ON SEQUENCE audit_logs_id_seq TO hsaai_app'):
                conn.execute(text(sql))
            path = Path(__file__).resolve().parents[2]/'alembic/versions/0010_advisory_plan_ledger.py'
            spec = importlib.util.spec_from_file_location('ledger_revision', path)
            revision = importlib.util.module_from_spec(spec); spec.loader.exec_module(revision)
            revision.op = Operations(MigrationContext.configure(conn)); revision.upgrade()
            if conn.execute(text("SELECT relrowsecurity AND relforcerowsecurity FROM pg_class WHERE oid='advisory_plan_executions'::regclass")).scalar() is not True:
                raise RuntimeError('Forced RLS missing')
    finally: owner.dispose()
    with GraphDatabase.driver('bolt://127.0.0.1:7687', auth=('neo4j','ci-only-graph-test'), connection_timeout=3) as driver:
        for _ in range(45):
            try: driver.verify_connectivity(); break
            except Exception: time.sleep(2)
        else: raise RuntimeError('Neo4j fixture unavailable')
        a,b,c = [evidence_key(row(i)) for i in range(3)]
        base = dict(SCOPE, classification='internal', deleted=False, visibility='workspace', allowed_roles=[], allowed_users=[])
        with driver.session(database='neo4j') as session:
            session.run('CREATE (a:PulseEvidence $a)-[:PULSE_ASSOCIATED $r]->(b:PulseEvidence $b), (a)-[:PULSE_ASSOCIATED $r]->(c:PulseEvidence $c)',
                        a=dict(base,evidence_key=a), b=dict(base,evidence_key=b), c=dict(base,evidence_key=c,tenant_id='tenant-b'), r=dict(base,source_key=a)).consume()

bootstrap()
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(lr.router)

@app.get('/fixture-health')
def health(): return {'ready':True}

async def checked(authorization):
    claims = await authenticate(authorization)
    if any(claims.get(k)!=v for k,v in SCOPE.items()): raise HTTPException(403)
    return claims

@app.post('/v1/search')
async def search(payload: dict, authorization: str | None = Header(default=None)):
    await checked(authorization)
    # Deliberately over-return an unauthorized synthetic chunk to test downstream ACL.
    return {'results':[row(i) for i in range(3)]}

@app.get('/v1/documents/{doc_id}')
async def document(doc_id: str, authorization: str | None = Header(default=None)):
    await checked(authorization)
    for i, doc in enumerate(DOCS):
        if doc['doc_id']==doc_id: return row(i)
    raise HTTPException(404)
