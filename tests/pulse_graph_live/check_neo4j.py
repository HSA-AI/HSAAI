"""Disposable synthetic Neo4j fixture. Run only on the isolated CI container."""
import os
import time
import uuid
from neo4j import GraphDatabase
from backend_core.pulse_graph import graph_scores, evidence_key

if (os.environ.get('CI') != 'true' or os.environ.get('HSAAI_PULSE_GRAPH_URI') != 'bolt://127.0.0.1:7687'
        or os.environ.get('HSAAI_PULSE_GRAPH_USER') != 'neo4j' or os.environ.get('HSAAI_PULSE_GRAPH_PASSWORD') != 'ci-only-graph-test'
        or os.environ.get('HSAAI_PULSE_GRAPH_DATABASE','neo4j') != 'neo4j'):
    raise RuntimeError('Only the disposable CI fixture is supported')

with GraphDatabase.driver(os.environ['HSAAI_PULSE_GRAPH_URI'],auth=('neo4j','ci-only-graph-test'),connection_timeout=3) as driver:
    for _ in range(45):
        try:
            driver.verify_connectivity();break
        except Exception:
            time.sleep(2)
    else:
        raise RuntimeError('Disposable Neo4j failed to start')
    cases = [
        ('allowed',{}, {}, {}, True),
        ('wrong tenant',{}, {'tenant_id':'other'}, {}, False),
        ('wrong workspace',{}, {'workspace_id':'other'}, {}, False),
        ('edge wrong tenant',{}, {}, {'tenant_id':'other'}, False),
        ('edge wrong workspace',{}, {}, {'workspace_id':'other'}, False),
        ('secret endpoint',{'classification':'confidential'}, {}, {}, False),
        ('secret edge',{}, {}, {'classification':'confidential'}, False),
        ('deleted endpoint',{}, {'deleted':True}, {}, False),
        ('deleted edge',{}, {}, {'deleted':True}, False),
        ('restricted endpoint',{}, {'visibility':'restricted','allowed_roles':['unrelated']}, {}, False),
        ('restricted edge',{}, {}, {'visibility':'restricted','allowed_users':['unrelated']}, False),
        ('public but explicit denied',{}, {}, {'visibility':'public','allowed_roles':['unrelated']}, False),
        ('missing ACL',{}, {}, {'allowed_roles':None}, False),
        ('unbound source',{}, {}, {'source_key':'wrong'}, False),
        ('stale content',{}, {'evidence_key':'wrong'}, {}, False),
        ('explicit allowed user',{}, {}, {'visibility':'restricted','allowed_users':['ci-user']}, True),
        ('explicit allowed role',{}, {'visibility':'restricted','allowed_roles':['hsaai_admin']}, {}, True),
    ]
    for label,ao,bo,ro,expected in cases:
        fixture=uuid.uuid4().hex
        claims={'tenant_id':fixture,'workspace_id':'ci-workspace','sub':'ci-user','roles':['hsaai_admin']}
        chunks=[{'doc_id':str(uuid.uuid4()),'chunk_index':0,'text':'synthetic policy A'}, {'doc_id':str(uuid.uuid4()),'chunk_index':1,'text':'synthetic policy B'}]
        ka,kb=map(evidence_key,chunks)
        base={'fixture_id':fixture,'tenant_id':fixture,'workspace_id':'ci-workspace','classification':'internal','deleted':False,'visibility':'workspace','allowed_roles':[],'allowed_users':[]}
        try:
            with driver.session(database='neo4j') as session:
                session.run('CREATE (a:PulseEvidence $a)-[:PULSE_ASSOCIATED $r]->(b:PulseEvidence $b)',a=dict(base,evidence_key=ka)|ao,b=dict(base,evidence_key=kb)|bo,r=dict(base,source_key=ka)|ro).consume()
            actual=graph_scores(chunks,claims)
            if actual != ([1.0,1.0] if expected else [0.0,0.0]):
                raise AssertionError(label)
            print('PASS:',label,flush=True)
        finally:
            with driver.session(database='neo4j') as session:
                session.run('MATCH (n:PulseEvidence {fixture_id:$fixture}) DETACH DELETE n',fixture=fixture).consume()
    print(f'LIVE NEO4J: {len(cases)}/{len(cases)} passed')
