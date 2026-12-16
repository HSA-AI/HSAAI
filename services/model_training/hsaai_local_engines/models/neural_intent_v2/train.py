import argparse, json, time, random, collections, hashlib
from pathlib import Path
import numpy as np
import torch
from torch import nn
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix
from runtime import features, vector, IntentEngine
ROOT=Path(__file__).resolve().parent

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);args=ap.parse_args()
    torch.set_num_threads(2);torch.manual_seed(42);np.random.seed(42);random.seed(42)
    old=json.loads((args.source/'meta.json').read_text()); oldz=np.load(args.source/'chatbot_model.npz',allow_pickle=False)
    tags=[];routes={};train=[];val=[];test=[]
    for line in (ROOT/'intent_examples.txt').read_text().splitlines():
        tag,route,tr,ev=line.split('|'); tags.append(tag);routes[tag]=route
        train.extend((x,tag) for x in tr.split(';')); e=ev.split(';'); val.append((e[0],tag));test.extend((x,tag) for x in e[1:])
    assert tags[:len(old['tags'])]==old['tags']; assert len(set(tags))==len(tags)
    original_train=list(train); original_norm={tuple(sorted(features(x))) for x,y in train};assert not any(tuple(sorted(features(x))) in original_norm for x,y in val+test)
    # Synthetic prefix augmentation only on train; exclude any normalized cross-split collisions.
    held={tuple(sorted(features(x))) for x,y in val+test}; seen=set(original_norm)
    for x,y in original_train:
        for s in ('من فضلك '+x, x+' لو سمحت'):
            f=tuple(sorted(features(s)))
            if f not in held and f not in seen: train.append((s,y));seen.add(f)
    vocab=old['vocab']+sorted(set().union(*(features(x) for x,y in train))-set(old['vocab'])); index={v:i for i,v in enumerate(vocab)};label={v:i for i,v in enumerate(tags)}
    def arrays(rows):return torch.from_numpy(np.stack([vector(x,index)[0] for x,y in rows])),torch.tensor([label[y] for x,y in rows])
    X,Y=arrays(train); V,VY=arrays(val); T,TY=arrays(test)
    sizes=[len(vocab),128,64,32,len(tags)]; layers=nn.ModuleList(nn.Linear(a,b) for a,b in zip(sizes,sizes[1:]));
    with torch.no_grad():
        for i,p in enumerate(('fc1','fc2','fc3','out')):
            w=torch.from_numpy(oldz[p+'_W'].T.astype('float32')); b=torch.from_numpy(oldz[p+'_b'].astype('float32'))
            layers[i].weight[:w.shape[0],:w.shape[1]].copy_(w);layers[i].bias[:len(b)].copy_(b)
    def forward(x,training=False):
        for layer in layers[:-1]: x=torch.nn.functional.dropout(torch.relu(layer(x)),p=.15,training=training)
        return layers[-1](x)
    opt=torch.optim.AdamW(layers.parameters(),lr=.0015,weight_decay=.0001);counts=torch.bincount(Y,minlength=len(tags)); weights=(counts.float().mean()/counts.float()).sqrt(); loss=nn.CrossEntropyLoss(weight=weights,label_smoothing=.025)
    best=-1; best_state=None; best_epoch=0
    for ep in range(1,121):
        for batch in torch.randperm(len(X)).split(64):
            opt.zero_grad(); l=loss(forward(X[batch],True),Y[batch]);l.backward();torch.nn.utils.clip_grad_norm_(layers.parameters(),5);opt.step()
        with torch.no_grad():
            pred=forward(V).argmax(1); acc=float((pred==VY).float().mean()); vl=float(nn.functional.cross_entropy(forward(V),VY)); score=acc-.01*vl
        if score>best: best=score;best_state={k:v.detach().clone() for k,v in layers.state_dict().items()};best_epoch=ep
        if ep%20==0: print(ep,acc,vl,flush=True)
        if ep-best_epoch>=35:break
    layers.load_state_dict(best_state)
    with torch.no_grad():
        w={p+s: (layers[i].weight.detach().numpy().T.copy() if s=='_W' else layers[i].bias.detach().numpy().copy()) for i,p in enumerate(('fc1','fc2','fc3','out')) for s in ('_W','_b')}; np.savez_compressed(ROOT/'chatbot_model.npz',**w)
        logits=forward(V); temps=[.75,1.,1.25,1.5,2.,2.5,3.];temp=min(temps,key=lambda t:float(nn.functional.cross_entropy(logits/t,VY)))
    responses={k:list(v) for k,v in old['responses'].items()}
    responses.update({'عن_البوت':['أنا HSAAI، محرك محلي لتصنيف النوايا العربية العامة والمؤسسية.'],'قدرات':['أصنف الطلبات وأقترح مسار المعالجة؛ تنفيذ الأدوات يتطلب ربطها والتحقق من الصلاحيات.'],'مساعدة':['اذكر المهمة بوضوح، مثل البحث في المعرفة أو مراجعة المخاطر أو تحليل البيانات.'],'حالة_البوت':['محرك تصنيف النوايا جاهز لاستقبال النص. لا أستطيع تأكيد حالة بقية الخدمات.'],'اسم_إدخال':['تم التعرف على نية تقديم الاسم؛ حفظ الاسم يحتاج إلى وحدة جلسة.'],'اسم_استعلام':['استرجاع الاسم يحتاج إلى وحدة جلسة مرتبطة.'],'وقت':['تم التعرف على طلب الوقت؛ يلزم ربط أداة الساعة.'],'تاريخ':['تم التعرف على طلب التاريخ؛ يلزم ربط أداة التقويم.'],'رياضيات':['تم التعرف على طلب الحساب؛ يلزم ربط أداة حساب آمنة.'],'ثناء':['شكرًا على تقييمك. لا يتغير النموذج تلقائيًا من المحادثة.'],'خارج_النطاق':['الطلب غير واضح أو خارج نطاق المحرك. أعد صياغته أو أحله إلى وحدة مناسبة.']})
    responses['ملل']=['يمكنك تجربة نشاط جديد أو قراءة موضوع يهمك.']
    routing={}
    for tag,route in routes.items():
        if route not in ('general','reject'): responses[tag]=[f'تم التعرف على طلب {tag.replace("_"," ")}. هذا تصنيف أولي؛ التنفيذ يتطلب وحدة مختصة وصلاحيات معتمدة.']
        routing[tag]={'route':route if route!='general' else 'chat.'+tag,'requires_authorization':route not in ('general','reject')}
    meta={'bot_name':'HSAAI','version':'2.0.0-prototype','sizes':sizes,'vocab':vocab,'tags':tags,'responses':responses,'threshold':.65,'cv_accuracy':None,'cv_std':None,'trained_at':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'hyperparams':{'epochs':ep,'selected_epoch':best_epoch,'batch':64,'lr':.0015,'hidden':[128,64,32],'dropout':.15,'seed':42,'activation':'relu','dtype':'float32','optimizer':'AdamW'},'preprocessing':'runtime.py: normalize + binary word/character ngrams 2–4','temperature':temp,'rejection':{'min_confidence':.65,'min_margin':.15,'min_feature_coverage':.25},'routing':routing,'source':{'legacy_cv_accuracy':old['cv_accuracy'],'legacy_cv_std':old['cv_std'],'legacy_weights_sha256':hashlib.sha256((args.source/'chatbot_model.npz').read_bytes()).hexdigest(),'legacy_meta_sha256':hashlib.sha256((args.source/'meta.json').read_bytes()).hexdigest(),'training':'warm start, all layers updated; synthetic replacement examples, original corpus unavailable'}}
    (ROOT/'meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    engine=IntentEngine(ROOT); result=[]
    for split,rows in [('validation',val),('test',test)]:
        for x,y in rows: result.append({'split':split,'text':x,'expected':y,**engine.predict(x)})
    def metrics(rows):
        y=[r['expected'] for r in rows];p=[r['intent'] for r in rows];raw=[r['candidate'] for r in rows];return {'n':len(rows),'raw_accuracy':accuracy_score(y,raw),'accuracy_with_rejection':accuracy_score(y,p),'macro_f1_with_rejection':f1_score(y,p,labels=sorted(set(y)),average='macro',zero_division=0),'rejected':sum(x=='خارج_النطاق' for x in p)}
    testrows=[r for r in result if r['split']=='test']; base=[]
    oldindex={v:i for i,v in enumerate(old['vocab'])}
    for r in testrows:
        if r['expected'] not in old['tags']:continue
        x,_=vector(r['text'],oldindex)
        for p in ('fc1','fc2','fc3'):x=np.maximum(x@oldz[p+'_W']+oldz[p+'_b'],0)
        a=x@oldz['out_W']+oldz['out_b'];base.append(old['tags'][int(np.argmax(a))]==r['expected'])
    report={'train_base':len(original_train),'train_augmented_total':len(train),'validation':metrics([r for r in result if r['split']=='validation']),'test':metrics(testrows),'test_general':metrics([r for r in testrows if r['expected'] in old['tags']]),'test_enterprise':metrics([r for r in testrows if r['expected'] not in old['tags']+['خارج_النطاق']]),'test_ood':metrics([r for r in testrows if r['expected']=='خارج_النطاق']),'legacy_general_raw_accuracy_same_examples_assumed_preprocessing':sum(base)/len(base),'parameters':sum(a.size for a in w.values()),'vocab':len(vocab),'classes':len(tags),'temperature':temp,'selected_epoch':best_epoch,'limitations':'All examples authored for this prototype; test phrases held out from training, not independently collected. Validation used for model selection and temperature. Rejection thresholds heuristic. Original training corpus and runtime absent.'}
    (ROOT/'evaluation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));(ROOT/'predictions.jsonl').write_text('\n'.join(json.dumps(r,ensure_ascii=False) for r in result)+'\n');(ROOT/'training_data.jsonl').write_text('\n'.join(json.dumps({'split':s,'text':x,'intent':y},ensure_ascii=False) for s,rows in [('train',train),('validation',val),('test',test)] for x,y in rows)+'\n')
    meta['evaluation']=report;(ROOT/'meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
if __name__=='__main__':main()
