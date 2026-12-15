"""Canonical public engine identity. Historical model IDs remain valid aliases."""
DIALOGUE_ID='hsaai_dialogue'
INTENT_ID='hsaai_intent'
KNOWLEDGE_ID='hsaai_knowledge'
ALIASES={'hsaai-dialogue-original':DIALOGUE_ID,'hsaai-neural-intent-v2':INTENT_ID,'hsaai-enterprise-hybrid-v1':KNOWLEDGE_ID}
ENGINES=(
 {'id':DIALOGUE_ID,'name':'HSAAI Dialogue','description_en':'Enterprise Conversational AI Engine','description_ar':'محرك الحوار المؤسسي'},
 {'id':INTENT_ID,'name':'HSAAI Intent','description_en':'Enterprise Neural Intent Engine','description_ar':'محرك فهم وتصنيف النوايا المؤسسية'},
 {'id':KNOWLEDGE_ID,'name':'HSAAI Knowledge','description_en':'Enterprise Knowledge Intelligence Engine','description_ar':'محرك المعرفة المؤسسية'},
)
def canonical_engine(value):return ALIASES.get(value,value)
