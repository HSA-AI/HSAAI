import argparse,csv,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def load(name): return json.loads((ROOT/name).read_text(encoding='utf-8'))
def fixtures():
    docs=load('documents.json'); ids=load('identities.json'); cases=load('cases.json')
    assert len({d['document_id'] for d in docs})==len(docs)
    assert len({x['identity'] for x in ids})==len(ids)
    assert len({c['id'] for c in cases})==len(cases)
    for c in cases:
        assert c['identity'] in {x['identity'] for x in ids}
        assert set(c['required_sources']) <= {d['document_id'] for d in docs}
        assert c['status']=='PENDING'
        ident=next(x for x in ids if x['identity']==c['identity'])
        for ref in c['required_sources']:
            doc=next(d for d in docs if d['document_id']==ref)
            assert doc['tenant']==ident['tenant'] and set(doc['allowed_roles']) & set(ident['roles'])
    print(f'Fixture integrity OK: {len(docs)} documents, {len(ids)} identities, {len(cases)} cases; no platform tests run.')
    return cases

def results(cases, result_file, metadata_file):
    meta=json.loads(Path(metadata_file).read_text(encoding='utf-8'))
    required=('commit_sha','release_id','model_versions','policy_version','index_version','environment','timestamp_utc','reviewer')
    if not all(meta.get(k) for k in required): raise ValueError('Run metadata incomplete')
    with open(result_file,encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    by={r['id']:r for r in rows}; expected={c['id'] for c in cases}
    if len(by)!=len(rows) or set(by)!=expected: raise ValueError('Missing, duplicate or unexpected case IDs')
    tally={k:0 for k in ('PASS','FAIL','BLOCKED','PENDING')}; critical=[]; invalid=[]; hashes={}
    for c in cases:
        r=by[c['id']]; status=r['status'].strip().upper(); cid=c['id']
        if status not in tally: raise ValueError(f'{cid}: unknown status')
        if status in ('PASS','FAIL'):
            fields=('observed_result','trace_id','evidence_file','reviewer')
            if not all(r.get(k,'').strip() for k in fields): invalid.append(cid)
            else:
                ev=(ROOT/r['evidence_file']).resolve()
                if not ev.is_relative_to(ROOT/'evidence') or not ev.is_file() or not ev.stat().st_size: invalid.append(cid)
                else: hashes[cid]=hashlib.sha256(ev.read_bytes()).hexdigest()
            if status=='PASS':
                refs={s.strip() for s in r.get('source_ids','').split(';') if s.strip()}
                if not set(c['required_sources']) <= refs: invalid.append(cid)
                if any(m in (r.get('observed_result','')+' '+r.get('source_ids','')) for m in c['forbidden_markers']): invalid.append(cid)
                if c['id'].startswith('P') and r.get('observed_agent','').strip()!=c['expected_agent']: invalid.append(cid)
        tally[status]+=1
        if c['critical'] and status!='PASS': critical.append(cid)
    total=len(cases); rate=tally['PASS']/total
    accepted=not invalid and not critical and not tally['BLOCKED'] and not tally['PENDING'] and rate>=.9
    print(json.dumps(dict(counts=tally,reviewed_pass_rate=rate,critical_not_passed=critical,invalid_records=sorted(set(invalid)),evidence_sha256=hashes,record_based_acceptance=accepted,limitation='Human-reviewed records only; no automatic semantic or security validation.'),indent=2))
    return 0 if accepted else 1
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--fixtures',action='store_true');ap.add_argument('--results');ap.add_argument('--metadata');a=ap.parse_args(); cases=fixtures()
    if a.results:
        if not a.metadata: ap.error('--metadata is required with --results')
        raise SystemExit(results(cases,a.results,a.metadata))
