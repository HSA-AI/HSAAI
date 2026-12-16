"""Read-only graph hints for already authorized RAG chunks. No graph content is returned.
The projection is deliberately separate from the legacy KG (which lacks complete ACLs).
"""
import hashlib
import json
import os
import re
from urllib.parse import urlsplit

from common.security.request_policy import verified_scope


class GraphUnavailable(RuntimeError):
    pass


# Static Cypher; even identity, scope and evidence keys are parameters. No APOC or writes.
# Every endpoint and edge must have explicit ACL fields. The edge's source must be
# one of the current, content-bound evidence endpoints, never a third document.
CYPHER = """
MATCH (a:PulseEvidence)-[r:PULSE_ASSOCIATED]-(b:PulseEvidence)
WHERE a.evidence_key IN $keys AND b.evidence_key IN $keys
  AND a.evidence_key < b.evidence_key
  AND r.source_key IN [a.evidence_key, b.evidence_key]
  AND all(x IN [a,r,b] WHERE
      x.tenant_id = $tenant AND x.workspace_id = $workspace
      AND x.deleted = false AND x.classification IN ['internal','public']
      AND x.visibility IN ['public','workspace','restricted']
      AND x.allowed_roles IS NOT NULL AND x.allowed_users IS NOT NULL
      AND ( (size(x.allowed_roles) = 0 AND size(x.allowed_users) = 0
             AND x.visibility IN ['public','workspace'])
         OR $subject IN x.allowed_users
         OR any(role IN $roles WHERE role IN x.allowed_roles) ))
RETURN DISTINCT a.evidence_key AS left_key, b.evidence_key AS right_key
ORDER BY left_key, right_key
LIMIT 67
"""


def evidence_key(chunk):
    """Bind a projection endpoint to the exact document, chunk index and text version."""
    value = [chunk['doc_id'], chunk['chunk_index'], chunk['text']]
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest()


def _config():
    uri = os.getenv('HSAAI_PULSE_GRAPH_URI', '')
    user = os.getenv('HSAAI_PULSE_GRAPH_USER', '')
    password = os.getenv('HSAAI_PULSE_GRAPH_PASSWORD', '')
    database = os.getenv('HSAAI_PULSE_GRAPH_DATABASE', 'neo4j')
    try:
        p = urlsplit(uri)
        host = p.hostname or ''
        if (p.scheme not in ('bolt', 'bolt+s') or p.username or p.password or p.path or p.query or p.fragment
                or not (host in ('neo4j','localhost','127.0.0.1') or re.fullmatch(r'neo4j\.[a-z0-9-]+\.svc(?:\.cluster\.local)?', host))
                or (p.scheme == 'bolt' and host not in ('localhost','127.0.0.1'))
                or p.port not in (None,7687) or not user or not password
                or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9.-]{0,62}', database)):
            raise ValueError('Invalid graph configuration')
    except ValueError as exc:
        raise GraphUnavailable('Graph configuration unavailable') from exc
    return uri,user,password,database


def _read_edges(keys, claims):
    tenant, workspace = verified_scope(claims)
    uri,user,password,database = _config()
    try:
        from neo4j import GraphDatabase, Query, READ_ACCESS
        with GraphDatabase.driver(uri, auth=(user,password), connection_timeout=3,
                                  connection_acquisition_timeout=4, max_transaction_retry_time=0) as driver:
            with driver.session(database=database, default_access_mode=READ_ACCESS, fetch_size=67) as session:
                result = session.run(Query(CYPHER, timeout=4), parameters={
                    'keys': keys, 'tenant': tenant, 'workspace': workspace,
                    'subject': claims['sub'], 'roles': claims['roles']})
                return [dict(row) for row in result]
    except Exception as exc:
        # Do not expose connection details, Cypher errors, IDs or credentials to clients.
        raise GraphUnavailable('Graph query unavailable') from exc


def graph_scores(chunks, claims):
    """Bounded graph degree on the authorized candidate set, not a fact extractor."""
    verified_scope(claims)
    if not isinstance(claims.get('sub'),str) or not claims['sub'].strip() or not isinstance(claims.get('roles'),list) or not all(isinstance(r,str) for r in claims['roles']):
        raise ValueError('Verified identity required')
    if not 1 <= len(chunks) <= 12:
        raise ValueError('Invalid graph candidate count')
    keys = [evidence_key(c) for c in chunks]
    if len(set(keys)) != len(keys):
        raise GraphUnavailable('Duplicate evidence keys')
    if len(keys) == 1:
        return [0.0]
    rows = _read_edges(keys, claims)
    if not isinstance(rows,list) or len(rows) > 66:
        raise GraphUnavailable('Invalid graph output')
    index = {key:i for i,key in enumerate(keys)}
    degree = [0] * len(keys)
    seen = set()
    for row in rows:
        if not isinstance(row,dict) or set(row) != {'left_key','right_key'}:
            raise GraphUnavailable('Invalid graph output')
        a,b = row['left_key'],row['right_key']
        if not isinstance(a,str) or not isinstance(b,str) or a not in index or b not in index or a >= b:
            raise GraphUnavailable('Unbound graph endpoint')
        if (a,b) in seen:
            continue
        seen.add((a,b)); degree[index[a]] += 1; degree[index[b]] += 1
    return [n/(len(keys)-1) for n in degree]
