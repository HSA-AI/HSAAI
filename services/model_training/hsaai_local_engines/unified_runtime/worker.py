"""Process entrypoint; only fixed, verified component code is imported."""
import json, sys
from pathlib import Path

def main():
    component, root=sys.argv[1:]; sys.path.insert(0,str(Path(root).resolve()))
    payload=json.load(sys.stdin); text=payload['text']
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
