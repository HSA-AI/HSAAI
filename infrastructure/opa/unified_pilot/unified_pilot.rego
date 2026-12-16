package hsaai.unified_pilot

# Compatible with the existing OPA 0.68 deployment. This policy is separate
# from legacy policies and can never grant write/dispatch privileges.
default allow = false

actions := {"plan", "knowledge.search", "knowledge.graph.search", "tools.catalog", "tools.preview", "orchestration.suggest", "orchestration.prepare", "orchestration.execute", "orchestration.status"}
tool_actions := {"tools.preview", "orchestration.prepare", "orchestration.execute"}
tools := {
    "hr.payroll_preview": "hr",
    "it.incident_cues": "it",
    "finance.budget_variance": "finance",
    "procurement.quotation_total": "procurement",
    "legal.risk_score": "legal",
    "operations.reorder_point": "operations",
    "knowledge.citation_coverage": "knowledge",
    "executive.target_attainment": "executive"
}

allow {
    input.mode == "read_only_pilot"
    actions[input.action]
    is_array(input.subject.roles)
    input.subject.roles[_] == "hsaai_admin"
    is_string(input.subject.sub)
    count(input.subject.sub) > 0
    valid_scope(input.subject.tenant_id)
    valid_scope(input.subject.workspace_id)
    input.subject.tenant_id == input.resource.tenant_id
    input.subject.workspace_id == input.resource.workspace_id
    data.pilot_controls.disabled == false
    is_object(data.pilot_controls.blocked_subjects)
    is_object(data.pilot_controls.blocked_actions)
    is_object(data.pilot_controls.blocked_tools)
    not data.pilot_controls.blocked_subjects[input.subject.sub]
    not data.pilot_controls.blocked_actions[input.action]
    tool_ok
}

valid_scope(value) {
    is_string(value)
    count(value) > 0
    count(value) <= 64
    value != "default"
    trim_space(value) == value
}

tool_ok {
    not input.tool
}

tool_ok {
    tool_actions[input.action]
    tools[input.tool.id] == input.tool.agent
    not data.pilot_controls.blocked_tools[input.tool.id]
}
