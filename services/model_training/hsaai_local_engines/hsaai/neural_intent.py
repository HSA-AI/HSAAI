"""Adapter for the exact user-supplied NIE V2; advisory only."""
import hashlib, importlib.util, threading
from pathlib import Path
from .engine_identity import INTENT_ID as MODEL_ID
ROOT=Path(__file__).resolve().parents[1]
FILES={'runtime.py': '34927c2a6261b4cedaf3247be379d3af2f0352e71c70b14dd923d0b30f3c707b', 'chatbot_model.npz': 'c46a7de9529ea08556d4d96cc0151167536381c1c32b5e9e1fb1350bf4d76248', 'meta.json': '60b659bf78d4fac5c15023a32286cbb1bdd45a5bf4669bd2cf4ad718e938a729'}
class NeuralIntent:
 def __init__(self, root=ROOT):
  folder=Path(root)/'models/neural_intent_v2'
  for name,digest in FILES.items():
   if hashlib.sha256((folder/name).read_bytes()).hexdigest()!=digest:raise ValueError('HSAAI Intent integrity mismatch')
  spec=importlib.util.spec_from_file_location('_hsaai_nie_v2_source',folder/'runtime.py')
  module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  self.engine=module.IntentEngine(folder);self.lock=threading.Lock()
 def predict(self,text):
  if not isinstance(text,str):raise ValueError('Text must be a string')
  with self.lock: result=self.engine.predict(text)
  if result.get('execute') is not False:raise ValueError('HSAAI Intent output must be advisory')
  return result
