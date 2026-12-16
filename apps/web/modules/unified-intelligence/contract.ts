/** Shared pilot client contract. Mirrored byte-for-byte in the native app. */
export type Json = null | boolean | number | string | Json[] | { [key: string]: Json };
export type Obj = { [key: string]: Json };
export type Tool = { tool_id: string; agent: string; fields: string[]; description: string };
export type Step = { id: string; tool_id: string; arguments: Record<string, string>; depends_on: string[] };
export type Prepared = { plan_id: string; expires_at: number; steps: Step[] };
export type Transport = (path: string, method: 'GET' | 'POST', body: Obj | undefined, signal: AbortSignal) => Promise<Json>;
export const BASE = '/v1/local-engines/unified/';
export const POST_PATHS = ['plan','knowledge/search','knowledge/graph/search','tools/preview','orchestration/suggest','orchestration/prepare','orchestration/execute'] as const;
export const AGENTS = ['hr','it','finance','procurement','legal','operations','knowledge','executive'] as const;
export const TOOL_IDS = ['hr.payroll_preview','it.incident_cues','finance.budget_variance','procurement.quotation_total','legal.risk_score','operations.reorder_point','knowledge.citation_coverage','executive.target_attainment'] as const;
const FIELDS = [ ['base','additions','deductions'], ['text'], ['budget','actual','kind','currency'], ['quantity','unit_price','discount_pct','freight','nonrecoverable_tax','currency'], ['likelihood','impact','currency'], ['daily_demand','lead_time_days','safety_stock'], ['claims_total','claims_with_citations'], ['actual','target'] ];
export class PilotError extends Error { constructor(public readonly status: number) { super('Pilot request failed'); } }
export function pathAllowed(path: string, method: string): boolean {
  return method === 'GET' ? path === 'tools' || /^orchestration\/status\/[a-f0-9]{32}$/.test(path) : method === 'POST' && (POST_PATHS as readonly string[]).includes(path);
}
export function obj(value: unknown): Obj {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new PilotError(502);
  return value as Obj;
}
export function parseCatalog(value: Json): Tool[] {
  const data = obj(value); if (data.mode !== 'read_only_tool_pilot' || !Array.isArray(data.tools) || data.tools.length > 8) throw new PilotError(502);
  const seen = new Set<string>();
  return data.tools.map(v => {
    const t = obj(v); const id = typeof t.tool_id === 'string' ? t.tool_id : ''; const i = (TOOL_IDS as readonly string[]).indexOf(id);
    if (i < 0 || seen.has(id) || t.agent !== AGENTS[i] || t.risk !== 'read_only_preview' || t.external_execution !== false || t.human_review_required !== true || !Array.isArray(t.fields) || t.fields.length !== FIELDS[i].length || !FIELDS[i].every(f => (t.fields as Json[]).includes(f)) || typeof t.description !== 'string') throw new PilotError(502);
    seen.add(id); return {tool_id:id,agent:AGENTS[i],fields:[...FIELDS[i]],description:t.description};
  });
}
export function normalizeValue(field: string, value: string): string {
  if (field === 'text') { if (value.length > 500 || !value.trim()) throw new PilotError(422); return value; }
  if (field === 'currency') { if (!/^[A-Z]{3}$/.test(value)) throw new PilotError(422); return value; }
  if (field === 'kind') { if (!['expense','revenue'].includes(value)) throw new PilotError(422); return value; }
  const clean = value.replace(/[٠-٩۰-۹٫]/g, c => '01234567890123456789.'['٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫'.indexOf(c)]);
  if (!/^[0-9]{1,15}(\.[0-9]{1,6})?$/.test(clean)) throw new PilotError(422);
  return clean;
}
export function makeArguments(tool: Tool, values: Record<string,string>): Record<string,string> {
  if (Object.keys(values).some(k => !tool.fields.includes(k))) throw new PilotError(422);
  return Object.fromEntries(tool.fields.map(f => [f,normalizeValue(f,values[f] ?? '')]));
}
export function normalizeSteps(steps: Step[], tools: Tool[]): Step[] {
  if (!steps.length || steps.length > 4) throw new PilotError(422);
  const ids = new Set(steps.map(s=>s.id)); if (ids.size !== steps.length) throw new PilotError(422);
  const clean = steps.map(s=> {
    const tool=tools.find(t=>t.tool_id===s.tool_id);
    if (!tool || !/^[A-Za-z][A-Za-z0-9_-]{0,31}$/.test(s.id) || s.depends_on.length > 3 || new Set(s.depends_on).size !== s.depends_on.length || s.depends_on.some(d=>!ids.has(d)||d===s.id)) throw new PilotError(422);
    return {id:s.id,tool_id:s.tool_id,arguments:makeArguments(tool,s.arguments),depends_on:[...s.depends_on].sort()};
  });
  const ordered: Step[]=[]; const done=new Set<string>();
  while(ordered.length<clean.length) { const ready=clean.filter(s=>!done.has(s.id)&&s.depends_on.every(d=>done.has(d))).sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0); if (!ready.length) throw new PilotError(422); for(const s of ready){ordered.push(s);done.add(s.id);} }
  return ordered;
}
export function parsePrepared(value: Json, expected: Step[], now = Date.now()): Prepared {
  const v=obj(value);
  if (v.mode !== 'read_only_dag' || v.status !== 'awaiting_confirmation' || v.requires_explicit_confirmation !== true || v.business_action_executed !== false || v.dispatch_allowed !== false || typeof v.plan_id !== 'string' || !/^[a-f0-9]{32}$/.test(v.plan_id) || typeof v.expires_at !== 'number' || !Number.isSafeInteger(v.expires_at) || v.expires_at*1000 <= now || v.expires_at*1000 > now+330000 || !Array.isArray(v.steps) || v.steps.length !== expected.length) throw new PilotError(502);
  // Compare exact normalized content; JSON key order from Python is irrelevant.
  for(let i=0;i<expected.length;i++){ const s=obj(v.steps[i]), e=expected[i], args=obj(s.arguments); if(Object.keys(s).length!==4 || s.id!==e.id || s.tool_id!==e.tool_id || JSON.stringify(s.depends_on)!==JSON.stringify(e.depends_on) || Object.keys(args).length!==Object.keys(e.arguments).length || Object.entries(e.arguments).some(([k,val])=>args[k]!==val)) throw new PilotError(502); }
  return {plan_id:v.plan_id,expires_at:v.expires_at,steps:JSON.parse(JSON.stringify(expected)) as Step[]};
}
export function executionBody(plan: Prepared, confirmed: boolean, now=Date.now()): Obj {
  if (!confirmed || plan.expires_at*1000<=now || !/^[a-f0-9]{32}$/.test(plan.plan_id)) throw new PilotError(409);
  return {plan_id:plan.plan_id,confirmed:true,steps:plan.steps};
}
export function safeResult(path: string, value: Json): Json {
  const v=obj(value);
  if (path==='plan' && (v.mode!=='advisory_pilot'||v.executed!==false||v.dispatch_allowed!==false)) throw new PilotError(502);
  if (path.startsWith('knowledge/') && (v.generated!==false||v.verified_facts!==false||!Array.isArray(v.results)||v.results.length>5)) throw new PilotError(502);
  if (path==='tools/preview' && (v.mode!=='read_only_tool_pilot'||v.business_action_executed!==false||v.dispatch_allowed!==false||v.computation_completed!==true||v.audit_recorded!==true)) throw new PilotError(502);
  if (path==='orchestration/suggest' && (v.mode!=='advisory_tool_suggestions'||v.dispatch_allowed!==false||v.business_action_executed!==false)) throw new PilotError(502);
  if (path==='orchestration/execute' && (v.mode!=='read_only_dag'||v.dispatch_allowed!==false||v.business_action_executed!==false||!['completed','partial','failed'].includes(String(v.status)))) throw new PilotError(502);
  if (path.startsWith('orchestration/status/') && (v.plan_id!==path.split('/').pop()||v.results_stored!==false)) throw new PilotError(502);
  return v;
}
export function httpsOrigin(raw: string): string {
  // Native pilot accepts only an explicit HTTPS origin (no credentials, path or query).
  const u = new URL(raw); if(u.protocol!=='https:'||u.username||u.password||u.pathname!=='/'||u.search||u.hash) throw new PilotError(503); return u.origin;
}
export function messageBody(text: string): Obj { if(!text.trim()||text.length>2000) throw new PilotError(422); return {message:text}; }
export function errorStatus(error: unknown): number { return error instanceof PilotError ? error.status : 503; }
