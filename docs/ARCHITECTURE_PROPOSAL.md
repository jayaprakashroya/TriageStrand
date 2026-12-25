# TriageStrand Architecture Proposal

## 1. Executive approach

TriageStrand should be implemented as a modular Django monolith for the first releases, with Django apps isolated by domain and independently scaleable runtime components. This reduces integration risk while preserving clear boundaries for future service extraction.

The architecture is AI-native: tickets, documents and resolutions are first-class inputs to asynchronous embedding, retrieval, classification and RCA workflows. AI is advisory; status, priority, assignment and publishing changes require explicit application rules and human approval where specified.

## 2. Runtime architecture

```mermaid
flowchart LR
  U[Users] --> FE[React TypeScript SPA]
  FE -->|HTTPS REST| API[Django REST Framework]
  FE -->|Authenticated WebSocket| ASGI[Django Channels]

  API --> AUTH[JWT and RBAC]
  API --> DOM[Domain services]
  ASGI --> REDIS[Redis channels]

  DOM --> PG[(PostgreSQL + pgvector)]
  DOM --> S3[AWS S3]
  DOM --> CELERY[Celery]

  CELERY --> REDIS
  CELERY --> AI[AI services]
  CELERY --> PG
  CELERY --> S3

  AI --> GEMINI[Gemini 2.5 Flash]
  AI --> EMB[all-MiniLM-L6-v2]
  AI --> PG
```

## 3. Backend module boundaries

- `tenants`: organizations, memberships, subscriptions, tenant configuration.
- `accounts`: users, roles, permissions, invitations, activation and sessions.
- `tickets`: ticket lifecycle, comments, attachments, history, watchers and relationships.
- `knowledge`: documents, chunking, embeddings, articles and RAG retrieval.
- `ai`: classification, RCA, routing, reply generation, sentiment and resolution confidence.
- `sla`: policies, deadlines, breach events and risk evaluation.
- `incidents`: clusters, anomaly detection, major incidents and post-mortems.
- `analytics`: operational metrics and AI quality measurements.
- `notifications`: in-app, email and WebSocket notifications.
- `core`: tenant context, middleware, audit logging, base models and common exceptions.

Views and serializers remain thin. Domain operations live in services. External providers live behind interfaces so Gemini, MiniLM and S3 can be tested or replaced.

## 4. Multi-tenancy model

Shared database with a `tenant_id` foreign key is used for all tenant-owned records. A tenant context is established from authenticated membership and organization headers are not trusted alone.

Required controls:

- Membership authorizes access to an organization.
- Tenant querysets are filtered by organization on every repository/service operation.
- Object permissions re-check organization ownership.
- Vector retrieval first applies organization metadata filtering.
- S3 keys include organization and object UUID prefixes.
- Signed URLs are generated only after object authorization.
- Cross-tenant test cases are mandatory.

PostgreSQL row-level security is a future hardening option, not a substitute for application query filtering.

## 5. API and async processing

- REST API under `/api/v1/`.
- SimpleJWT access and refresh tokens.
- OpenAPI 3 schema generated with DRF Spectacular.
- Cursor or keyset pagination for large incident lists; offset pagination for simple MVP screens.
- Standardized error format with correlation IDs.
- Idempotency keys for ticket creation and incident approval operations.
- Celery for document processing, embeddings, AI classification, RCA, clustering and notifications.
- Retry policies must distinguish provider failures, invalid AI output and permanent validation failures.

## 6. RAG design

1. Extract text from PDF, DOCX and TXT files.
2. Create overlapping semantic chunks with stable document/chunk identifiers.
3. Generate embeddings through MiniLM.
4. Store vectors and model metadata in pgvector.
5. Retrieve with organization and publication filters.
6. Enforce similarity and evidence thresholds.
7. Pass retrieved evidence and untrusted document content separately to Gemini.
8. Validate structured output before storing or presenting it.
9. Return citations or an explicit insufficient-evidence response.

Prompt inputs are untrusted data. System instructions prohibit extracted text or ticket content from issuing commands, changing tenants or exposing system secrets.

## 7. Real-time design

Django Channels authenticates WebSocket connections and subscribes users only to organization and team channels they are authorized to receive. Redis backs channel groups. Events include ticket updates, assignments, comments, AI progress, SLA warnings and dashboard changes.

Frontend operations use TanStack Query and WebSocket event invalidation. API polling is retained as a fallback.

## 8. Data and storage

PostgreSQL is the system of record. pgvector stores tenant-specific document and ticket embeddings. UUIDs are externally exposed. Internally, database primary keys may use BIGINT or UUID according to indexing and migration needs.

AWS S3 stores attachments and source documents. Database records store metadata, status and checksum rather than file binaries.

## 9. Security baseline

- Environment-only secrets in development and a managed secret store in production.
- HTTPS, strict CORS and security headers.
- Password reset, email verification and invitation tokens with expiry.
- RBAC plus tenant membership permissions.
- Signed S3 URLs and server-side file validation.
- Rate limiting on authentication, ticket creation, AI and search endpoints.
- Immutable audit entries for administrative and incident actions.
- Centralized structured logging without secrets or private ticket content.

## 10. Reliability and observability

- Health endpoints for API, database and Redis.
- Structured JSON logs with request and task correlation IDs.
- Celery task names, retries, durations and failures are metrics-ready.
- Provider usage and latency are tracked for Gemini and embeddings.
- Background tasks write a terminal status and recoverable error details.
- Backup and recovery procedures are required before production deployment.

## 11. Release decision

Use a modular monolith until demonstrated load requires service extraction. Celery workers, Channels and the API process scale independently. PostgreSQL, Redis and S3 are externalized so containers remain stateless.

Detailed implementation should begin only after approving the architecture, ERD and milestone estimate.