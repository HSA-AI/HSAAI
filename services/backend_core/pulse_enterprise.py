"""Opt-in read-only RAG re-ranking. Trust only verified RAG ACLs, never client evidence.
No Knowledge Hub approval equivalence, LLM generation or external execution.
"""
import math
import os
import re
from urllib.parse import urlsplit

import httpx
from common.security.request_policy import verified_scope
from unified_runtime.runtime import RuntimeUnavailable
from backend_core.pulse_graph import graph_scores, GraphUnavailable


class EvidenceUnavailable(RuntimeError):
    pass


def _strings(value):
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def _allowed(row, claims):
    """Conservative pilot ACL: no missing fields or sensitive classifications."""
    tenant, workspace = verified_scope(claims)
    if not isinstance(row, dict) or row.get('tenant_id') != tenant or row.get('workspace_id') != workspace:
        return False
    if row.get('deleted') is not False or row.get('classification') not in ('internal', 'public'):
        return False
    acl = row.get('acl')
    if not isinstance(acl, dict) or acl.get('tenant_id') != tenant or acl.get('workspace_id') != workspace:
        return False
    roles, users = acl.get('allowed_roles'), acl.get('allowed_users')
    if not _strings(roles) or not _strings(users) or not _strings(claims.get('roles')):
        return False
    visibility = acl.get('visibility')
    if visibility not in ('public', 'workspace', 'restricted'):
        return False
    # Explicit restrictions apply even to public visibility in this pilot.
    if roles or users:
        return claims['sub'] in users or bool(set(roles)&set(claims['roles']))
    return visibility in ('public', 'workspace')


def _base_url():
    url = os.getenv('RAG_ENGINE_URL', 'http://rag_engine:8030').rstrip('/')
    parsed = urlsplit(url)
    # Narrower than generic egress helper: only configured RAG service DNS or loopback.
    host = parsed.hostname or ''
    if (parsed.scheme not in ('http', 'https') or parsed.username or parsed.password or
        parsed.path or parsed.query or parsed.fragment or
        not (host in ('rag_engine', 'rag-engine', 'rag-service', 'localhost', '127.0.0.1') or
             re.fullmatch(r'rag-(?:engine|service)\.[a-z0-9-]+\.svc(?:\.cluster\.local)?', host))):
        raise EvidenceUnavailable('RAG upstream not allowed')
    return url


def _metadata(client, base, doc_id, claims):
    response = client.get(f'{base}/v1/documents/{doc_id}')
    if response.status_code == 404:
        return False
    response.raise_for_status()
    row = response.json()
    return isinstance(row, dict) and row.get('doc_id') == doc_id and _allowed(row, claims)


def search_evidence(query, top_k, claims, authorization, runtime, *, graph=False):
    verified_scope(claims)
    if not isinstance(claims.get('sub'), str) or not claims['sub'].strip() or not _strings(claims.get('roles')):
        raise ValueError('Invalid identity')
    if not isinstance(authorization, str) or not authorization.lower().startswith('bearer ') or not authorization[7:].strip():
        raise ValueError('Bearer required')
    if not isinstance(query, str) or not 1 <= len(query.strip()) <= 2000 or type(top_k) is not int or not 1 <= top_k <= 5:
        raise ValueError('Invalid search')
    base = _base_url()
    candidates, seen, verified = [], set(), {}
    try:
        # Do not use proxy credentials or redirects. Forward the caller's token, not service admin credentials.
        with httpx.Client(timeout=4, follow_redirects=False, trust_env=False, headers={'Authorization': authorization}) as client:
            response = client.post(f'{base}/v1/search', json={'query': query, 'top_k': 12, 'mode': 'hybrid'})
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict) or data.get('error') or not isinstance(data.get('results'), list) or len(data['results']) > 12:
                raise EvidenceUnavailable('Invalid RAG result')
            for row in data['results']:
                if not _allowed(row, claims) or row.get('point_type') != 'chunk':
                    continue
                doc_id, index, text = row.get('doc_id'), row.get('chunk_index'), row.get('text')
                if not isinstance(doc_id, str) or not re.fullmatch(r'[0-9a-fA-F-]{36}', doc_id) or type(index) is not int or index < 0 or not isinstance(text, str) or not 1 <= len(text.strip()) <= 6000:
                    continue
                key = (doc_id, index)
                if key in seen:
                    continue
                if doc_id not in verified:
                    verified[doc_id] = _metadata(client, base, doc_id, claims)
                if not verified[doc_id]:
                    continue
                seen.add(key)
                candidates.append({'doc_id': doc_id, 'chunk_index': index, 'text': text})
            out = {'model_id':'hsaai_knowledge', 'implementation':'HSAAI-KNOW Pulse', 'mode':'rag_acl_rerank_pilot', 'generated':False, 'verified_facts':False, 'results':[]}
            if graph:
                out.update(mode='rag_graph_rerank_pilot', graph_used=False, graph_scope='authorized_candidates_only')
            if not candidates:
                return dict(out,status='no_evidence')
            scores = runtime.rank_evidence(query,[x['text'] for x in candidates]).get('scores')
            if not isinstance(scores, list) or len(scores) != len(candidates):
                raise RuntimeUnavailable('Invalid Pulse score set')
            ranks, used = [], set()
            for score in scores:
                if not isinstance(score, dict):
                    raise RuntimeUnavailable('Invalid Pulse score')
                i, sem, lex = score.get('index'), score.get('semantic'), score.get('lexical')
                if (type(i) is not int or not 0 <= i < len(candidates) or i in used or
                    any(type(v) not in (int,float) or not math.isfinite(v) for v in (sem,lex)) or not -1.001 <= sem <= 1.001 or not 0 <= lex <= 1):
                    raise RuntimeUnavailable('Invalid Pulse score')
                used.add(i)
                if lex > 0:  # Original uploaded-corpus lexical support guard.
                    ranks.append((.75*sem+.25*lex,i,sem,lex))
            if graph and ranks:
                # Recheck every participant before and after graph influence. If access
                # changes, fail the whole graph response instead of leaking its rank effects.
                graph_candidates = [candidates[i] for _,i,_,_ in ranks]
                def recheck_all():
                    for doc_id in sorted({c['doc_id'] for c in graph_candidates}):
                        if not _metadata(client, base, doc_id, claims):
                            raise EvidenceUnavailable('Graph evidence scope changed')
                recheck_all()
                graph_values = graph_scores(graph_candidates, claims)
                if (not isinstance(graph_values,list) or len(graph_values)!=len(ranks) or
                        any(type(v) not in (int,float) or not math.isfinite(v) or not 0 <= v <= 1 for v in graph_values)):
                    raise GraphUnavailable('Invalid graph scores')
                out['graph_used'] = any(v > 0 for v in graph_values)
                fused = []
                for (score,i,sem,lex),g in zip(ranks,graph_values):
                    # At most 10% weight. No graph links means original ordering.
                    fused.append((.9*score+.1*g if out['graph_used'] else score,i,sem,lex,g))
                fused.sort(key=lambda r:(-r[0],r[1]))
                recheck_all()
                out['results'] = [dict(candidates[i],score=round(score,6),semantic_score=round(sem,6),lexical_score=round(lex,6),graph_score=round(g,6)) for score,i,sem,lex,g in fused[:top_k]]
                return dict(out,status='evidence_candidates')
            ranks.sort(key=lambda r:(-r[0],r[1]))
            # Check current document ACL again before returning a selected chunk.
            final_docs = {}
            for score,i,sem,lex in ranks:
                c = candidates[i]
                if c['doc_id'] not in final_docs:
                    final_docs[c['doc_id']] = _metadata(client,base,c['doc_id'],claims)
                if final_docs[c['doc_id']]:
                    out['results'].append(dict(c,score=round(score,6),semantic_score=round(sem,6),lexical_score=round(lex,6)))
                if len(out['results']) == top_k:
                    break
            return dict(out,status='evidence_candidates' if out['results'] else 'no_evidence')
    except (httpx.HTTPError, ValueError, GraphUnavailable) as exc:
        raise EvidenceUnavailable('RAG unavailable or invalid') from exc
