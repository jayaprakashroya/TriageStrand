# TriageStrand Requirements Traceability

This matrix maps the specification's major requirement areas to implementation modules and acceptance evidence.

| Requirement area | Backend modules | Frontend modules | Required evidence |
|---|---|---|---|
| Multi-tenant authentication and RBAC | `tenants`, `accounts`, `core` | `auth`, `settings` | Cross-tenant API tests, JWT tests, invitation and activation tests |
| Ticket lifecycle | `tickets`, `sla`, `notifications` | `tickets`, `dashboard` | State-transition tests, history tests, attachment tests |
| AI classification | `ai`, `tickets`, `usage` | `tickets`, `ai-assistant` | Structured-output schema tests and labelled classification evaluation |
| RCA and citations | `ai`, `knowledge` | `ai-assistant`, `tickets` | Evidence IDs, citation correctness tests and insufficient-evidence cases |
| Semantic similar tickets | `tickets`, `ai` | `ai-assistant`, `tickets` | Tenant-filtered vector search benchmarks |
| Intelligent routing | `ai`, `accounts`, `tickets` | `tickets` | Agent/team ranking tests and human approval audit |
| RAG knowledge | `knowledge`, `ai`, `core` | `knowledge`, `tickets` | Upload pipeline tests, chunk dedupe tests and cross-tenant retrieval tests |
| Ticket clustering | `incidents`, `ai` | `incidents`, `dashboard` | Cluster recurrence tests and anomaly threshold tests |
| Predictive SLA risk | `sla`, `tickets`, `analytics` | `dashboard`, `tickets` | Rules baseline tests and historical metric evaluation |
| Conversational creation | `ai`, `tickets` | `ai-assistant` | Confirmation flow tests and duplicate detection tests |
| Resolution confidence | `ai`, `tickets` | `tickets`, `ai-assistant` | Human outcome tracking and calibration checks |
| Post-mortems | `incidents`, `analytics` | `incidents` | Draft/approval workflow tests |
| Knowledge auto-enrichment | `knowledge`, `ai`, `tickets` | `knowledge`, `tickets` | Draft-only publication tests and source reference checks |
| Real-time updates | `notifications`, `core` | shared WebSocket client | Authenticated channel tests and reconnection fallback tests |
| Analytics | `analytics`, `tickets`, `sla`, `ai` | `dashboard`, `analytics` | Fixture-based metric tests and role dashboard tests |
| Notifications | `notifications`, `tickets`, `sla` | notifications UI | Event recipient tests and retry tests |
| Security | `core`, all tenant modules | API client | Tenant, file, prompt-injection and authentication security tests |
| Deployment | Docker, Nginx, AWS configuration | frontend build | Clean environment deployment and restore drill |

## Acceptance coverage

- AC-01: organization registration and isolation tests.
- AC-02: tenant isolation suite across APIs and vector retrieval.
- AC-03: ticket lifecycle and state-machine tests.
- AC-04: Gemini response schema validation and classification evaluation.
- AC-05: tenant-specific RAG retrieval tests.
- AC-06: answer and citation traceability tests.
- AC-07: semantic retrieval benchmark and resolved-ticket filters.
- AC-08: Celery success, retry and failed-task tests.
- AC-09: Channels authentication and live event tests.
- AC-10: rules-based SLA risk tests.
- AC-11: role-specific analytics tests.
- AC-12: recommendation outcome workflow tests.
- AC-13: task failure, logging and recovery tests.
- AC-14: automated unit, API, integration and security test suites.
- AC-15: production deployment and smoke test evidence.

## Delivery gates

No milestone closes without:

1. Automated tests for the milestone scope.
2. Tenant isolation verification where tenant-owned data is touched.
3. Structured logging and recoverable failure behavior.
4. API and UI documentation.
5. Explicit evidence for acceptance criteria affected by the milestone.

## Product non-negotiables

- AI may recommend but cannot silently publish, resolve or assign critical work.
- Tenant IDs filter every database and vector query.
- AI evidence and verified data must remain visually distinguishable.
- LLM confidence must not be described as calibrated probability without outcome-based validation.
- Resolved tickets are not trusted knowledge until the resolution is reviewed or meets explicit verification rules.