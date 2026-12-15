"""Local intent inference; no tools executed and no network calls."""
import json,re,unicodedata
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent

def normalize(text):
    text=unicodedata.normalize('NFKC',text).lower()
    text=re.sub(r'[\u064b-\u065f\u0670\u0640]','',text)
    text=text.translate(str.maketrans({'أ':'ا','إ':'ا','آ':'ا','ٱ':'ا','ى':'ي','ة':'ه','ؤ':'و','ئ':'ي','ء':''}))
    text=text.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹','01234567890123456789'))
    return re.findall(r'[\u0621-\u063a\u0641-\u064a]+|[a-z]+|[0-9]+',text)

def features(text):
    words=normalize(text); f=set(words)
    for w in words:
        for n in (2,3,4):
            f.update(f'c{n}:'+w[i:i+n] for i in range(len(w)-n+1))
    return f

def vector(text,index):
    x=np.zeros(len(index),dtype=np.float32)
    f=features(text); ids=[index[t] for t in f if t in index]; x[ids]=1
    return x, len(ids)/max(len(f),1)

class IntentEngine:
    def __init__(self, root=ROOT):
        root=Path(root); self.meta=json.loads((root/'meta.json').read_text(encoding='utf-8'))
        self.index={v:i for i,v in enumerate(self.meta['vocab'])}
        with np.load(root/'chatbot_model.npz',allow_pickle=False) as z:
            self.weights={k:z[k] for k in z.files}
        sizes=self.meta['sizes']; assert len(self.index)==sizes[0] and len(self.meta['tags'])==sizes[-1]
        for i,p in enumerate(('fc1','fc2','fc3','out')):
            assert self.weights[p+'_W'].shape==(sizes[i],sizes[i+1]) and self.weights[p+'_b'].shape==(sizes[i+1],)
            assert all(np.isfinite(self.weights[p+s]).all() for s in ('_W','_b'))
    def predict(self,text):
        if not isinstance(text,str): raise TypeError('text must be str')
        if len(text)>4000: return {'intent':'خارج_النطاق','route':'reject','reason':'input_too_long','execute':False}
        x,coverage=vector(text,self.index)
        for p in ('fc1','fc2','fc3'): x=np.maximum(x@self.weights[p+'_W']+self.weights[p+'_b'],0)
        logits=x@self.weights['out_W']+self.weights['out_b']; logits=logits/self.meta.get('temperature',1.0); prob=np.exp(logits-logits.max()); prob/=prob.sum()
        order=np.argsort(prob)[::-1]; j,k=map(int,order[:2]); tag=self.meta['tags'][j]; score=float(prob[j]); margin=score-float(prob[k]); rules=self.meta['rejection']
        reject=tag=='خارج_النطاق' or not np.any(vector(text,self.index)[0]) or score<rules['min_confidence'] or margin<rules['min_margin'] or coverage<rules['min_feature_coverage']
        intent='خارج_النطاق' if reject else tag
        info=self.meta['routing'][intent]
        return {'intent':intent,'candidate':tag,'confidence':round(score,6),'margin':round(margin,6),'feature_coverage':round(coverage,6),'route':info['route'],'requires_authorization':info['requires_authorization'],'execute':False,'response':self.meta['responses'][intent][0]}

if __name__=='__main__':
    import sys
    engine=IntentEngine()
    if len(sys.argv)>1: print(json.dumps(engine.predict(' '.join(sys.argv[1:])),ensure_ascii=False,indent=2))
    else:
        while True:
            try: text=input('HSAAI > ')
            except (EOFError,KeyboardInterrupt): break
            if text.strip() in ('exit','quit'): break
            print(json.dumps(engine.predict(text),ensure_ascii=False))
