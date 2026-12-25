# TriageStrand Milestone and Delivery Estimate

## Estimation assumptions

- Scrum team: 1 technical lead/full-stack engineer, 2 backend engineers, 2 frontend engineers, 1 QA engineer and 1 DevOps/AI specialist.
- Estimates are planning ranges for an integrated MVP and exclude major AWS procurement, legal review and lengthy security certification work.
- External credentials for Gemini and AWS must be available before AI and attachment milestones begin.
- Docker Desktop is a local prerequisite; production AWS infrastructure is separate from MVP development.
- Estimates are indicative and should be rebaselined after M1 approval.

## M1 - Architecture and database design

**Expected duration:** 1 to 2 weeks

Deliverables:

- Approved architecture proposal
- Approved ERD and migrations plan
- API convention and error design
- Tenant isolation threat model
- Milestone backlog and AI evaluation plan

Exit criteria:

- Architecture owners approve module boundaries.
- Database keys, tenant filters and vector indexing approach are agreed.
- Security and test strategies are approved.

## M2 - Backend foundation and authentication

**Expected duration:** 3 to 4 weeks

Deliverables:

- PostgreSQL and Redis configuration
- Tenant, membership, role and permission models
- JWT login, refresh, logout and password reset
- Invitations and email verification
- Organization setup and audit logging
- OpenAPI foundation

Exit criteria:

- Cross-tenant access attempts fail automatically.
- Authentication and permission tests pass.
- Database migrations run from a clean environment.

## M3 - Tickets and frontend foundation

**Expected duration:** 4 to 6 weeks

Deliverables:

- Ticket lifecycle and state transitions
- Comments, attachments and history
- Search, filters, watchers and escalation
- Role dashboards and ticket screens
- S3 signed uploads/downloads
- Email and in-app notifications

Exit criteria:

- End-to-end ticket creation and resolution works.
- Agents and requesters see only authorized tickets.
- Core API and UI tests pass.

## M4 - AI classification, RAG and RCA

**Expected duration:** 5 to 7 weeks

Deliverables:

- Document upload and processing pipeline
- MiniLM embeddings and pgvector retrieval
- Tenant-aware RAG search
- Gemini structured classification
- RCA with evidence and citations
- Similar resolved ticket retrieval
- Celery job statuses and retries

Exit criteria:

- Classification output is schema-validated.
- RAG never crosses tenant boundaries.
- Insufficient evidence produces a traceable response.
- Retrieval and AI test datasets are established.

## M5 - Advanced AI features

**Expected duration:** 5 to 8 weeks

Deliverables:

- AI routing and agent assist
- Rules-based predictive SLA risk
- Ticket clustering and anomaly detection
- Proactive knowledge suggestions
- Resolution confidence evaluation
- Knowledge article drafts
- AI outcome tracking

Exit criteria:

- Recommendations can be accepted, edited or rejected.
- SLA risk and cluster decisions are explainable.
- Verified resolutions are separated from unverified AI output.

## M6 - Real-time and analytics

**Expected duration:** 3 to 5 weeks

Deliverables:

- Authenticated organization WebSocket channels
- Live ticket, comment, assignment and AI events
- Role-specific dashboards
- SLA and operational analytics
- API polling fallback

Exit criteria:

- Authorized users receive live updates.
- Unauthorized channel subscriptions fail.
- Dashboard metrics match database test fixtures.

## M7 - Testing and security review

**Expected duration:** 3 to 5 weeks

Deliverables:

- Unit and API test suite
- Tenant isolation and prompt-security tests
- RAG relevance and citation tests
- Celery and WebSocket tests
- Performance and load benchmark
- Security remediation report

Exit criteria:

- Major acceptance criteria AC-01 through AC-14 pass.
- No unresolved cross-tenant vulnerability.
- API and vector search targets are benchmarked, not assumed.

## M8 - Production and handover

**Expected duration:** 3 to 6 weeks

Deliverables:

- AWS EC2, Docker and Nginx deployment
- Production configuration and secrets
- Monitoring and alerting
- Backup and recovery procedure
- Deployment and operations guide
- User and administrator documentation
- Source code, migrations and test reports

Exit criteria:

- AC-15 deployment is confirmed.
- Backup restoration is demonstrated.
- Operations runbooks and handover sessions are complete.

## Indicative total

A complete release across M1 to M8 is approximately **27 to 43 engineering weeks** with the proposed team. A smaller Release 1 MVP is approximately **13 to 19 weeks** from M1 through initial ticket, knowledge and AI capability, excluding production hardening and advanced differentiators.

## Release recommendation

- Release 1: M1 through the core portions of M4 and M6.
- Release 2: routing, agent assist, proactive suggestions and rules-based SLA risk.
- Release 3: anomaly detection, conversational ticket creation, post-mortems and cross-ticket learning.
- Release 4: production SaaS operations, billing, monitoring and advanced security testing.

## Required approval before full implementation

Do not begin broad feature implementation until these three items are approved:

1. Architecture proposal
2. Database ERD and schema plan
3. Milestone estimate and release scope