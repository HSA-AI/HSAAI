"""Adapter for the user-supplied Arabic classifier. No retraining or weight edits."""
from pathlib import Path
import hashlib, threading
from .engine_identity import DIALOGUE_ID as MODEL_ID
ROOT=Path(__file__).resolve().parents[1]
FILES={'chatbot_model.npz':'14cc89f68ddcc7989277746fcd0ceb94691b755c9ca17368796bc05a17b9c773','meta.json':'967135c69ab445058e2aca3eddee0fa2ed97bf9a77973c732d8d14403ec124e2'}
class OriginalDialogue:
 def __init__(self,root=ROOT):
  self.path=Path(root)/'models/dialogue_original';self.lock=threading.Lock()
  for name,digest in FILES.items():
   if hashlib.sha256((self.path/name).read_bytes()).hexdigest()!=digest:raise ValueError('HSAAI Dialogue model integrity mismatch')
  import numpy as np
  from bot.chat import ArabicChatbot
  with np.load(self.path/'chatbot_model.npz',allow_pickle=False) as z:
   if sum(z[k].size for k in z.files)!=240215 or any(z[k].dtype.kind!='f' or not np.isfinite(z[k]).all() for k in z.files):raise ValueError('Invalid original weights')
  self.engine=ArabicChatbot(str(self.path))
 def respond(self,text,memory=None):
  if not isinstance(text,str) or not 1<=len(text.strip())<=300:raise ValueError('Original dialogue supports 1–300 characters per message')
  with self.lock:
   try:out=self.engine.get_response(text,memory or {})
   except (OverflowError,ValueError):raise ValueError('Input exceeds original dialogue calculation limits')
  # Preserve source metadata and weights. Replace only explicit legacy self-identification phrases at presentation.
  out['reply']=out['reply'].replace('أنا «نور»','أنا HSAAI Assistant').replace('اسمي نور!','اسمي HSAAI Assistant!')
  return out
