# Alpha 7.3 — enterprise tool previews

Opt-in administrator pilot, disabled by default. Both `HSAAI_UNIFIED_PILOT=1` and
`HSAAI_AGENT_TOOLS_PILOT=1` are required along with the existing verified private
`HSAAI_UNIFIED_BUNDLE`. No change to the bundle or model weights. No business
record updates, payments, tickets, orders, external connectors or automatic
model dispatch. Do not expose the pilot to production users yet.

- GET `/v1/local-engines/unified/tools`: allowed tool IDs and exact argument names.
- POST `/v1/local-engines/unified/tools/preview`: explicit tool ID and arguments.
  Example JSON: `{"tool_id":"finance.budget_variance","arguments":{"budget":"100","actual":"120","kind":"expense","currency":"USD"}}`.
  Use the same authenticated gateway as the existing platform. The router requires
  chat:write and agents:execute, plus platform administrator, authenticated subject
  and explicit non-default tenant/workspace. Disabled agents are not exposed.
- Inputs: nonnegative integer or decimal strings (no binary floating-point,
  exponent notation or nested data); currency uppercase three letters where
  required by the original module. IT accepts at most 500 characters of incident
  description. Do not enter credentials or personal data. No source records are read.
- The worker calls original fixed functions from the immutable verified bundle.
  Model predictions do not supply arguments or automatically invoke tools.
  Outputs are advisory; human review required is a label, not an approval workflow.
- Authorization is rechecked in a fresh session after computation, before returning
  results. The existing audit table records actor, scope, fixed tool ID and outcome
  for authorized computation attempts, without values or result text. Audit commit
  failure suppresses the result. No exactly-once guarantees or tamper-evident audit.
- Existing per-process semaphore limits concurrent inference/preview; it is not
  a distributed quota. The isolated subprocess is not an OS security sandbox.
- The legacy `department_agents.key` global UNIQUE constraint is retained (migration
  0005 and runs FK); per-tenant independent agent configuration requires a separate
  schema migration and acceptance test. This pilot respects the current scoped
  lookup and tests other-tenant/other-workspace rows separately.

Existing private `unified-cloud.yml` discovers all tests in `tests/unified_runtime`.
The new tests exercise the real original tool implementations and SQLite audit
transactions; authenticated API tests mock token verification. Live Keycloak,
OPA, PostgreSQL RLS, actual approval/connector execution and UI are out of scope.
No changes to previous Neo4j workflow. Use only reviewed source commits in private CI.
