"""Static read-only tool allowlist. No arbitrary module names or inferred arguments."""
from dataclasses import dataclass
from types import MappingProxyType
import re


@dataclass(frozen=True)
class Tool:
    agent: str
    component: str
    fields: tuple[str, ...]
    description: str


TOOLS = MappingProxyType({
    'hr.payroll_preview': Tool('hr','HR',('base','additions','deductions'),'Arithmetic payroll preview; no entitlement or payment'),
    'it.incident_cues': Tool('it','IT',('text',),'Extract stated priority, environment and CVE candidates; no network access'),
    'finance.budget_variance': Tool('finance','FIN',('budget','actual','kind','currency'),'Expense or revenue budget variance'),
    'procurement.quotation_total': Tool('procurement','PROC',('quantity','unit_price','discount_pct','freight','nonrecoverable_tax','currency'),'Quotation cost preview; no supplier award'),
    'legal.risk_score': Tool('legal','LEGAL',('likelihood','impact','currency'),'User supplied ordinal risk ratings; no legal conclusion'),
    'operations.reorder_point': Tool('operations','OPS',('daily_demand','lead_time_days','safety_stock'),'Reorder point in consistent stock units; no purchase'),
    'knowledge.citation_coverage': Tool('knowledge','KNOW',('claims_total','claims_with_citations'),'Citation coverage, not factual accuracy'),
    'executive.target_attainment': Tool('executive','EXEC',('actual','target'),'Target attainment percentage; comparable units and periods'),
})


def validate_tool(tool_id, arguments):
    if not isinstance(tool_id,str) or tool_id not in TOOLS:
        raise ValueError('Unknown tool')
    tool = TOOLS[tool_id]
    if not isinstance(arguments,dict) or set(arguments) != set(tool.fields):
        raise ValueError('Invalid tool fields')
    clean = {}
    for key in tool.fields:
        value = arguments[key]
        if key == 'text':
            if not isinstance(value,str) or not 1 <= len(value.strip()) <= 500 or len(value)>500:
                raise ValueError('Invalid incident text')
        elif key == 'currency':
            if not isinstance(value,str) or not re.fullmatch('[A-Z]{3}',value):
                raise ValueError('Explicit currency required')
        elif key == 'kind':
            if value not in ('expense','revenue'):
                raise ValueError('Expense or revenue required')
        else:
            if type(value) not in (str,int):
                raise ValueError('Use decimal strings or integers')
            value = str(value).translate(str.maketrans('٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫','01234567890123456789.'))
            if not re.fullmatch(r'[0-9]{1,15}(?:\.[0-9]{1,6})?',value):
                raise ValueError('Invalid nonnegative decimal')
        clean[key] = value
    return tool, clean


def describe_tools(allowed):
    return [{'tool_id':k,'agent':v.agent,'fields':list(v.fields),'description':v.description,
             'risk':'read_only_preview','external_execution':False,'human_review_required':True}
            for k,v in TOOLS.items() if v.agent in allowed]
