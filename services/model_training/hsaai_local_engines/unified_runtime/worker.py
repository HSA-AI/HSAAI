"""Process entrypoint; only fixed, verified component code is imported."""
import json, sys
from pathlib import Path

def run_tool(component, tool, args):
    # Fixed imports from the verified component directory. No model or client can
    # choose an import, command, connector, operation name, or destination.
    if (component, tool) == ('HR','hr.payroll_preview'):
        from core import preview_payroll
        result = preview_payroll(**args)
    elif (component, tool) == ('IT','it.incident_cues'):
        from core import extract
        result = {'results': extract(args['text']), 'status':'stated_cues_only', 'execute':False}
    elif (component, tool) == ('FIN','finance.budget_variance'):
        from finance_engine import calculate
        result = calculate('budget_variance', {k:v for k,v in args.items() if k!='currency'}, args['currency'])
    elif (component, tool) == ('PROC','procurement.quotation_total'):
        from procurement_engine import calculate
        result = calculate('quotation_total', {k:v for k,v in args.items() if k!='currency'}, args['currency'])
    elif (component, tool) == ('LEGAL','legal.risk_score'):
        from legal_engine import calculate
        result = calculate('risk_score', {k:v for k,v in args.items() if k!='currency'}, args['currency'])
    elif (component, tool) == ('OPS','operations.reorder_point'):
        from ops_engine import calculate
        result = calculate('reorder_point', args)
    elif (component, tool) == ('KNOW','knowledge.citation_coverage'):
        from knowledge_engine import calculate
        result = calculate('citation_coverage', args)
    elif (component, tool) == ('EXEC','executive.target_attainment'):
        from executive_engine import calculate
        result = calculate('target_attainment', args)
    else:
        raise ValueError('Unknown tool binding')
    if result.get('execute') is not False:
        raise RuntimeError('Unsafe tool result')
    # Do not echo raw inputs. No database records or actions are produced here.
    result.pop('inputs', None)
    result['requires_human_review'] = True
    return result


def main():
    component, root=sys.argv[1:]; sys.path.insert(0,str(Path(root).resolve()))
    payload=json.load(sys.stdin)
    if 'tool' in payload:
        try:
            result=run_tool(component,payload['tool'],payload['arguments'])
        except ValueError:
            result={'invalid_arguments':True}
        print(json.dumps(result,ensure_ascii=False,allow_nan=False)); return
    text=payload['text']
    if component=='Dialogue':
        from dialogue_engine import DialogueEngine
        result=DialogueEngine().answer(text)
    elif component=='Intent':
        from intent_engine import IntentEngine
        result=IntentEngine().route(text)
    elif component=='KNOW-Pulse':
        if 'candidates' in payload:
            # Original feature extractor, forward pass and frozen weights; no SQLite/demo access.
            import numpy as np
            from train_pulse import ROOT, features, forward, lexical, DIM, HIDDEN, EMBED
            with np.load(ROOT/'models/pulse/hsaai_know_pulse_model.npz', allow_pickle=False) as f:
                weights={k:f[k] for k in f.files}
            shapes={'W1':(DIM,HIDDEN),'b1':(HIDDEN,),'W2':(HIDDEN,EMBED),'b2':(EMBED,)}
            if set(weights)!=set(shapes) or any(weights[k].shape!=v or not np.isfinite(weights[k]).all() for k,v in shapes.items()):
                raise ValueError('Invalid Pulse weights')
            vectors=forward(np.stack([features(t) for t in [text]+payload['candidates']]),weights)[0]
            result={'scores':[{'index':i,'semantic':float(v@vectors[0]),'lexical':float(lexical(text,t))} for i,(v,t) in enumerate(zip(vectors[1:],payload['candidates']))]}
        else:
            from hsaai_know_pulse import Pulse
            result=Pulse().search(text,scope='demo',mode='graph',top_k=3)
    else:
        from intelligence import IntentModel
        result=IntentModel().predict(text)
    print(json.dumps(result,ensure_ascii=False,allow_nan=False))
if __name__=='__main__': main()
