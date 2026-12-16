// Real Chromium -> Next.js BFF -> live pilot router. No browser interception.
// CI-only session cookie bootstrap; does not test the login form/OIDC PKCE.
import { chromium } from 'playwright';
import assert from 'node:assert/strict';
import { writeFileSync } from 'node:fs';
import { performance } from 'node:perf_hooks';
import { execFileSync } from 'node:child_process';
const origin='http://127.0.0.1:3000', issuer='http://127.0.0.1:8080/realms/hsaai-pilot-ci';
assert.equal(process.env.GITHUB_ACTIONS,'true');
const checks=[];
function check(name, condition, ms=null) { assert.ok(condition,name); checks.push({name,ms}); console.log(`PASS: ${name}${ms===null?'':` (${ms} ms)`}`); }
async function token(username) {
  const response=await fetch(issuer+'/protocol/openid-connect/token',{method:'POST',body:new URLSearchParams({grant_type:'password',client_id:'ci-client',username,password:'synthetic-ci-password-only'})});
  assert.equal(response.status,200,'synthetic token issuance');
  const value=(await response.json()).access_token; assert.equal(typeof value,'string'); return value;
}
const browser=await chromium.launch({headless:true});
let failure;
try {
  const context=await browser.newContext(); const page=await context.newPage();
  await page.goto(origin+'/api/health');
  const call=async (path, body, expected=200, extra={})=>{
    const start=performance.now();
    const result=await page.evaluate(async ({path,body,extra})=>{
      const res=await fetch('/api/unified-intelligence/'+path,{method:body===undefined?'GET':'POST',headers:{'X-Requested-With':'XMLHttpRequest',...(body===undefined?{}:{'Content-Type':'application/json'}),...extra},...(body===undefined?{}:{body:JSON.stringify(body)}),cache:'no-store'});
      return {status:res.status,cache:res.headers.get('cache-control'),data:await res.json()};
    },{path,body,extra});
    assert.equal(result.status,expected,`${path}: expected ${expected}`); assert.match(result.cache||'',/no-store/);
    return {data:result.data,ms:Math.round(performance.now()-start)};
  };
  const login=async(username)=>{await context.clearCookies();await context.addCookies([{name:'hsaai_access_token',value:await token(username),url:origin,httpOnly:true,sameSite:'Strict'}]);};
  await call('tools',undefined,401); check('anonymous BFF access denied',true);
  await login('ci-user'); await call('tools',undefined,403); check('non-admin denied by live policy',true);
  await login('ci-admin');
  const catalog=await call('tools'); check('eight authorized tools',catalog.data.tools.length===8,catalog.ms);
  check('cookie not readable by browser JS',!(await page.evaluate(()=>document.cookie)).includes('hsaai_access_token'));
  await call('tools',undefined,403,{'X-Requested-With':'invalid'}); check('BFF request header required',true);
  await call('tools',undefined,200,{'X-Tenant-ID':'tenant-b'}); check('forged browser scope ignored',true);
  const plan=await call('plan',{message:'تحليل الميزانية ومراجعة عقد',synthetic_demo:true});
  check('original Dialogue Intent and specialists',plan.data.dialogue?.answer && plan.data.suggestions.some(s=>s.agent==='finance') && plan.data.suggestions.some(s=>s.agent==='legal') && plan.data.executed===false,plan.ms);
  check('original Pulse synthetic inference',plan.data.synthetic_evidence?.generated===false && plan.data.synthetic_evidence.results.length>0);
  const suggested=await call('orchestration/suggest',{message:'تحليل انحراف الميزانية'});
  check('neural tool suggestion never invents arguments',suggested.data.suggestions.length===1 && suggested.data.suggestions[0].tool_id==='finance.budget_variance' && suggested.data.suggestions[0].arguments_required===true && !('arguments' in suggested.data.suggestions[0]) && suggested.data.dispatch_allowed===false,suggested.ms);
  const rag=await call('knowledge/search',{query:'سياسة الإجازات السنوية',top_k:3});
  check('Pulse reranks synthetic authorized candidates',rag.data.generated===false && rag.data.results.length===2 && !JSON.stringify(rag.data).includes('FOREIGN-SCOPE-CANARY'),rag.ms);
  const graph=await call('knowledge/graph/search',{query:'سياسة الإجازات السنوية',top_k:3});
  check('live Neo4j contributes only authorized candidates',graph.data.graph_used===true && graph.data.results.length===2 && graph.data.results.every(r=>r.graph_score===1) && !JSON.stringify(graph.data).includes('FOREIGN-SCOPE-CANARY'),graph.ms);
  const steps=[{id:'budget',tool_id:'finance.budget_variance',arguments:{budget:'100',actual:'120',kind:'expense',currency:'USD'},depends_on:[]},{id:'stock',tool_id:'operations.reorder_point',arguments:{daily_demand:'10',lead_time_days:'5',safety_stock:'15'},depends_on:['budget']}];
  const preview=await call('tools/preview',{tool_id:steps[0].tool_id,arguments:steps[0].arguments});
  check('actual finance tool arithmetic',preview.data.result.results.variance==='20.00' && preview.data.business_action_executed===false,preview.ms);
  for (const [id,args,valid] of [
    ['hr.payroll_preview',{base:'100',additions:'20',deductions:'10'},r=>r.net==='110'],
    ['it.incident_cues',{text:'critical production CVE-2025-12345'},r=>r.results.stated_priority==='critical' && r.results.environment==='production' && r.results.cve_candidates.includes('CVE-2025-12345')],
    ['procurement.quotation_total',{quantity:'2',unit_price:'100',discount_pct:'10',freight:'5',nonrecoverable_tax:'2',currency:'USD'},r=>r.results.total==='187.00'],
    ['legal.risk_score',{likelihood:'3',impact:'4',currency:'USD'},r=>r.results.risk_score==='12'],
    ['operations.reorder_point',steps[1].arguments,r=>r.results.reorder_point_units==='65.00'],
    ['knowledge.citation_coverage',{claims_total:'10',claims_with_citations:'7'},r=>r.results.rate_pct==='70.00'],
    ['executive.target_attainment',{actual:'80',target:'100'},r=>r.results.value==='80.00'],
  ]) {
    const v=await call('tools/preview',{tool_id:id,arguments:args});
    check('original tool '+id,valid(v.data.result) && v.data.business_action_executed===false && v.data.audit_recorded===true,v.ms);
  }
  const p=await call('orchestration/prepare',{steps}); const id=p.data.plan_id;
  check('durable plan awaits confirmation',p.data.status==='awaiting_confirmation' && /^[a-f0-9]{32}$/.test(id),p.ms);
  await call('orchestration/execute',{plan_id:id,steps,confirmed:false},422); check('explicit confirmation enforced',true);
  const changed=structuredClone(steps); changed[0].arguments.actual='999';
  await call('orchestration/execute',{plan_id:id,steps:changed,confirmed:true},409); check('changed plan cannot execute',true);
  await login('ci-other-admin'); await call('orchestration/status/'+id,undefined,404); check('same-scope different actor cannot read plan',true);
  await login('ci-tenant-b'); await call('orchestration/status/'+id,undefined,404); check('different tenant cannot read plan',true);
  await login('ci-admin');
  const done=await call('orchestration/execute',{plan_id:id,steps,confirmed:true});
  check('two original tools execute in DAG order',done.data.status==='completed' && done.data.completed_count===2 && done.data.steps[0].id==='budget' && done.data.steps[1].id==='stock' && done.data.steps[1].preview.result.results.reorder_point_units==='65.00' && done.data.business_action_executed===false,done.ms);
  const status=await call('orchestration/status/'+id);
  check('persisted status without stored results',status.data.status==='completed' && status.data.completed_count===2 && status.data.results_stored===false,status.ms);
  await call('orchestration/execute',{plan_id:id,steps,confirmed:true},409); check('replay denied',true);
  await call('unknown',undefined,404); check('unknown BFF endpoint denied',true);
  execFileSync('docker',['stop','hsaai-e2e-opa'],{stdio:'ignore'});
  await call('tools',undefined,503); check('real OPA outage fails closed',true);
  await context.close();
} catch(e) {failure=e;console.error('E2E failed:',e.message);}
finally {await browser.close(); writeFileSync(process.env.HSAAI_E2E_REPORT||'e2e-results.json',JSON.stringify({schema:1,source_sha:process.env.SOURCE_SHA,scope:'browser BFF + pilot router, synthetic RAG upstream',checks,failures:failure?1:0},null,2));}
console.log(`RESULT: browser_e2e_checks=${checks.length} failures=${failure?1:0}`);
if(failure) process.exitCode=1;
