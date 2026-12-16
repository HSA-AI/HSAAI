"""Process entrypoint; only fixed, verified component code is imported."""
import json, sys
from pathlib import Path

def main():
    component, root=sys.argv[1:]; sys.path.insert(0,str(Path(root).resolve()))
    text=json.load(sys.stdin)['text']
    if component=='Dialogue':
        from dialogue_engine import DialogueEngine
        result=DialogueEngine().answer(text)
    elif component=='Intent':
        from intent_engine import IntentEngine
        result=IntentEngine().route(text)
    elif component=='KNOW-Pulse':
        from hsaai_know_pulse import Pulse
        result=Pulse().search(text,scope='demo',mode='graph',top_k=3)
    else:
        from intelligence import IntentModel
        result=IntentModel().predict(text)
    print(json.dumps(result,ensure_ascii=False,allow_nan=False))
if __name__=='__main__': main()
