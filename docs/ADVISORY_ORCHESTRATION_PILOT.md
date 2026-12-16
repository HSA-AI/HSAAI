# HSAAI Alpha 7.4 — bounded multi-agent advisory orchestration

## Scope and deployment boundary

This is a disabled-by-default, platform-admin-only research pilot over the eight existing read-only preview tools. No new neural weights, connectors, payments, purchases, writes to business records, autonomous dispatch, or independent second-person approval. The existing secure RAG/GraphRAG routes and Dialogue/Intent contracts are preserved. The new pilot does not automatically retrieve enterprise documents or pass results from one tool into another. The DAG dependencies express ordering and failure propagation, not implicit data flow or semantic verification.

The new routes require `chat:write`, `agents:execute`, `workflows:execute` and the existing platform-admin/explicit non-default tenant/workspace checks. Authorization is rechecked before the plan, before each preview and after previews. The existing identity token is verified by the host; live Keycloak/OPA and full deployed end-to-end acceptance remain future gates.

Do not enable this on a production system from this patch. The new revision `0010_advisory_plan_ledger` extends `0009_enterprise_scope` with a metadata-only ledger and forced tenant/workspace RLS on PostgreSQL. Test migration and backup procedures on a disposable staging copy before enabling the pilot. The migration intentionally refuses downgrade to preserve execution records. The isolated PostgreSQL CI job exercises the new revision, not the complete migration chain. Production database privileges and deployment wiring must be reviewed separately.

To enable in an authorized isolated environment only, supply `HSAAI_UNIFIED_PILOT=1`, `HSAAI_AGENT_TOOLS_PILOT=1`, `HSAAI_ORCHESTRATION_PILOT=1`, the verified `HSAAI_UNIFIED_BUNDLE` path and a fresh secret `HSAAI_ORCHESTRATION_HMAC_KEY` (64 hexadecimal digits from 32 random bytes, managed outside Git). All backend replicas must use the same secret and ledger. Never put the key in source, logs, frontend or GitHub public workflows. Rotate it to invalidate pending confirmations. No changes to the weight bundle are required.

## API: `/v1/local-engines/unified/orchestration`

- `POST /suggest` with `{"message":"تحليل انحراف الميزانية"}` invokes frozen Intent and permitted specialist models. Only matching non-abstaining specialist labels from a narrow static mapping become tool suggestions. The output lists required arguments but never supplies invented values or executes tools. Unmapped/abstaining/denied tasks remain unresolved. At most four explicit tasks.
- `POST /prepare` with a `steps` array validates the fixed allowlist and builds a deterministic topological ordering (one to four steps). It does not invoke tools. Example:

```json
{"steps":[
  {"id":"risk","tool_id":"legal.risk_score","arguments":{"likelihood":"3","impact":"4","currency":"USD"},"depends_on":["budget"]},
  {"id":"budget","tool_id":"finance.budget_variance","arguments":{"budget":"100","actual":"120","kind":"expense","currency":"USD"},"depends_on":[]},
  {"id":"stock","tool_id":"operations.reorder_point","arguments":{"daily_demand":"10","lead_time_days":"5","safety_stock":"15"},"depends_on":[]}
]}
```

- `POST /execute`: submit the returned `plan_id`, the reviewed `steps` (same normalized arguments/dependencies) and the JSON boolean `confirmed: true`. The requester explicitly confirms their own plan; this is not a legally binding signature or separate approver. The server checks the HMAC-bound plan, its five-minute confirmation expiry, same actor/tenant/workspace and current permissions. It atomically changes the ledger state from `awaiting_confirmation` to `running` and commits **before** calling tools. A consumed plan cannot run twice. Two separately prepared plans are distinct and may run; this is not global exactly-once processing. The plan does not execute business mutations.
- `GET /status/{plan_id}` returns only the requesting actor's scoped state and counts, not any inputs or results. A prepared plan expires without computation. A domain-invalid step blocks dependants; independent branches can continue. Authorization/infrastructure failure suppresses all returned results and stops the plan. Counts on an aborted plan describe released results, not necessarily calculations already performed. A crashed worker can leave a plan `running`; never retry the same consumed plan automatically. Prepare and explicitly confirm a new plan after review. No background job or resume is implemented. Retention, rate/capacity controls across replicas and stale-state reconciliation require production design.

The metadata ledger stores a keyed fingerprint, identity/scope, status, expiry and counts. Audit logs store static identifiers/status, not original arguments or results. Results exist in the execute response only. A status query after network loss cannot recover results. Request bodies still need redaction in deployment-level access/APM logging.

## Verification

Private `unified-cloud.yml` automatically discovers `tests/unified_runtime`. It uses the original bundle with SHA-256 `248b949e4ffaac5fea9f48082125f19b22d1c1383ba0e07fc07637b4bb4979f3`. Review the public source commit before granting it access to the private bundle. The new public `advisory-plan-live.yml` uses only synthetic data and the actual revision/ledger claim path on PostgreSQL 16, including RLS across tenants/workspaces, scope-forged insert denial and concurrent claim; no private weights. The original Neo4j live workflow is separate and does not automatically re-run on this new branch. Do not merge or tag as production until new results and broader acceptance tests are reviewed.
