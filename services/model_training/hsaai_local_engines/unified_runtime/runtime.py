"""Verify immutable source bundle; isolate module namespaces with short-lived processes.
Only synthetic reference retrieval and neural inference are exposed. No tenant storage.
"""
import hashlib, json, os, subprocess, sys, tempfile, zipfile
from pathlib import Path, PurePosixPath
from .registry import COMPONENTS, AGENTS, CATALOG_KEYS, BUNDLE_SHA256

WORKER = Path(__file__).with_name('worker.py')
class RuntimeUnavailable(RuntimeError): pass

def digest(data): return hashlib.sha256(data).hexdigest()

class Runtime:
    def __init__(self, bundle):
        self.bundle = Path(bundle)
        # Hold the same verified bytes throughout each request, not a mutable archive path.
        try:
            self.raw = self.bundle.read_bytes() if self.bundle.stat().st_size < 100_000_000 else b''
        except OSError as exc: raise RuntimeUnavailable('Model bundle unavailable') from exc
        if digest(self.raw) != BUNDLE_SHA256: raise RuntimeUnavailable('Model bundle integrity failure')

    def infer(self, component, text, *, demo=False):
        if component not in COMPONENTS or not isinstance(text,str) or not 1 <= len(text.strip()) <= 2000:
            raise ValueError('Invalid component or text')
        if component == 'KNOW-Pulse' and demo is not True:
            raise ValueError('Pulse pilot supports synthetic reference scope only')
        return self._run(component, {'text': text})

    def rank_evidence(self, query, texts):
        """Score only caller-authorized candidates; never retrieve from the demo corpus."""
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 2000:
            raise ValueError('Invalid query')
        if not isinstance(texts, list) or not 1 <= len(texts) <= 12 or any(
                not isinstance(t, str) or not 1 <= len(t.strip()) <= 6000 for t in texts):
            raise ValueError('Invalid evidence candidates')
        return self._run('KNOW-Pulse', {'text': query, 'candidates': texts})

    def invoke_tool(self, tool_id, arguments):
        """Run an explicit, allowlisted calculation against the verified bundle."""
        from .tools import validate_tool
        tool, clean = validate_tool(tool_id, arguments)
        result = self._run(tool.component, {'tool': tool_id, 'arguments': clean})
        if result == {'invalid_arguments': True}:
            raise ValueError('Tool arguments rejected')
        if result.get('execute') is not False or result.get('requires_human_review') is not True:
            raise RuntimeUnavailable('Unsafe tool response')
        return result

    def _run(self, component, payload):
        import io
        with tempfile.TemporaryDirectory(prefix='hsaai-infer-') as tmp, zipfile.ZipFile(io.BytesIO(self.raw)) as z:
            root=Path(tmp); manifest=json.loads(z.read('manifest.json'))[component]
            for rel, sha in manifest.items():
                p=PurePosixPath(rel)
                if p.is_absolute() or '..' in p.parts or '\\' in rel: raise RuntimeUnavailable('Unsafe manifest')
                # Exclude inactive preserved weights, tests, and archived code.
                if not ((len(p.parts)==1 and p.suffix=='.py') or (p.parts[0] in {'models','datasets','knowledge','knowledge_engine_data'} and 'preserved' not in p.parts)):
                    continue
                data=z.read('blobs/'+sha)
                if digest(data)!=sha: raise RuntimeUnavailable('File integrity failure')
                path=root/rel; path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(data)
            # Do not forward application environment, credentials, PYTHONPATH, or user input as shell commands.
            env={'PATH':os.defpath,'HOME':tmp,'LANG':'C.UTF-8','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
            try:
                p=subprocess.run([sys.executable,'-I',str(WORKER),component,tmp],input=json.dumps(payload),text=True,capture_output=True,timeout=30,env=env,cwd=tmp)
                if p.returncode: raise RuntimeUnavailable('Component inference failed: '+component)
                result=json.loads(p.stdout)
                if not isinstance(result,dict): raise RuntimeUnavailable('Invalid component response')
                return result
            except (subprocess.TimeoutExpired,OSError,ValueError) as exc: raise RuntimeUnavailable('Component unavailable: '+component) from exc

    def plan(self,text,*,allowed_agents, demo=False):
        # allowed_agents must be determined by the authenticated host, never client parameters.
        if not set(allowed_agents)<=set(CATALOG_KEYS.values()): raise ValueError('Invalid allowed agent scope')
        routing=self.infer('Intent',text)
        dialogue=self.infer('Dialogue',text)
        suggestions=[]; denied=0
        for proposal in routing.get('proposals',[]):
            key=proposal.get('agent')
            if key not in AGENTS or CATALOG_KEYS[key] not in allowed_agents:
                denied+=1; continue
            prediction=self.infer(AGENTS[key],proposal['query'])
            suggestions.append({'agent':CATALOG_KEYS[key], 'intent':proposal['intent'], 'action':proposal['action'], 'prediction':prediction})
        # Never echo unrestricted routing details or execute suggested actions.
        evidence=self.infer('KNOW-Pulse',text,demo=True) if demo else None
        return {'mode':'advisory_pilot','status':'needs_review' if denied or routing.get('status')!='proposal_ready' or any(x['prediction'].get('abstained') for x in suggestions) else 'proposal_ready', 'dialogue':dialogue, 'suggestions':suggestions, 'denied_count':denied,'synthetic_evidence':evidence,'executed':False,'dispatch_allowed':False,'requires_authorization':True}
