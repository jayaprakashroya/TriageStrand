# TriageStrand Database ERD and Schema Plan

## ERD overview

```mermaid
erDiagram
  ORGANIZATION ||--o{ MEMBERSHIP : has
  USER ||--o{ MEMBERSHIP : joins
  ROLE ||--o{ MEMBERSHIP : assigned
  ORGANIZATION ||--o{ TEAM : owns
  TEAM ||--o{ TEAM_MEMBERSHIP : contains
  USER ||--o{ TEAM_MEMBERSHIP : belongs

  ORGANIZATION ||--o{ TICKET : owns
  USER ||--o{ TICKET : requests
  TEAM o|--o{ TICKET : handles
  USER o|--o{ TICKET : assigned
  TICKET ||--o{ TICKET_COMMENT : contains
  TICKET ||--o{ TICKET_ATTACHMENT : contains
  TICKET ||--o{ TICKET_HISTORY : records
  TICKET ||--o{ TICKET_WATCHER : has

  TICKET ||--o{ TICKET_ANALYSIS : analyzed
  TICKET ||--o{ AI_RECOMMENDATION : receives
  AI_RECOMMENDATION ||--o{ AI_RECOMMENDATION_OUTCOME : evaluated

  ORGANIZATION ||--o{ KNOWLEDGE_DOCUMENT : owns
  KNOWLEDGE_DOCUMENT ||--o{ DOCUMENT_CHUNK : contains
  ORGANIZATION ||--o{ KNOWLEDGE_ARTICLE : owns

  ORGANIZATION ||--o{ SLA_CONFIGURATION : configures
  TICKET ||--o{ SLA_EVENT : tracks
  ORGANIZATION ||--o{ INCIDENT_CLUSTER : owns
  INCIDENT_CLUSTER }o--o{ TICKET : groups
  ORGANIZATION ||--o{ MAJOR_INCIDENT : owns

  ORGANIZATION ||--o{ NOTIFICATION : owns
  USER ||--o{ NOTIFICATION : receives
  ORGANIZATION ||--o{ AUDIT_LOG : owns
  ORGANIZATION ||--o{ USAGE_RECORD : measures
```

## Core tenant entities

### Organization

- `id` UUID primary key
- `name`, `slug`, `status`
- branding JSON
- AI configuration JSON
- retention configuration JSON
- timestamps and soft deletion

### User

- `id` UUID primary key
- email, normalized email, password hash
- display name and status
- email verification state
- timestamps and soft deletion

A user may belong to multiple organizations through Membership.

### Membership

- organization, user and role foreign keys
- invitation status and activation state
- invited-by and timestamps
- unique organization/user constraint

### Role and permissions

Roles include Super Admin, Tenant Admin, Manager, Agent and End User. Permissions are stored with role/permission mappings so organization-specific overrides can be added later.

Super Admin access is platform-wide and must be audited. Tenant-scoped requests cannot grant themselves higher roles.

## Ticket entities

### Ticket

- organization, public UUID, sequence/display ID
- title, description, category, priority, severity
- status and requester
- assigned team and agent
- SLA deadline and timestamps
- embedding status and current embedding model/version
- soft deletion

Every ticket write must append a history record. The status transitions are validated by a state machine rather than patched without rules.

### Comments and attachments

Comments distinguish public replies from internal notes. Attachments store S3 metadata, MIME type, size, checksum and processing status. Download requires authorization and a short-lived signed URL.

### Watchers and relationships

Ticket watchers track notification recipients. Parent-child relationships and duplicate references use explicit link records because tickets may have several relationship types.

## AI entities

### TicketAnalysis

Stores classification, priority/severity recommendations, extracted keywords, components, sentiment, confidence metadata, model identity, prompt/template version and raw validation status. The record must distinguish model output from verified operator decisions.

### AIRecommendation

Stores recommendation type, payload JSON, evidence citations, model version, status, accepting/rejecting/editing outcome and operator feedback. Confidence is stored as a label or calibrated score only after outcome validation.

### AIRecommendationOutcome

Stores whether the recommendation was accepted, edited or rejected and the eventual resolution outcome. This supports cross-ticket learning and avoids using unverified recommendations as trusted knowledge.

## RAG entities

### KnowledgeDocument

Stores organization, title, description, category, source metadata, current version, S3 object key, processing status and publication state.

### DocumentChunk

Stores document, chunk order, text, metadata, embedding model, checksum and pgvector embedding. A unique organization/document/checksum constraint prevents duplicate chunks.

Indexes include tenant, document, model and an HNSW or IVFFlat vector index appropriate to benchmarked data volume.

### KnowledgeArticle

Stores published or draft article content, category, tags, source references, version and verification status. AI-generated drafts require administrator approval before publication.

## SLA and incident entities

SLAConfiguration stores response and resolution targets by priority and organization calendar. SLAEvent stores deadlines, pauses, completions and breach status.

IncidentCluster stores organization, centroid or representative embedding, ticket count, affected category/service, risk state and last detected time. MajorIncident stores approval state, responsible teams, timeline, impact and linked tickets.

## Audit and usage entities

AuditLog stores organization, actor, action, object type, object UUID, changes and correlation ID. UsageRecord stores provider, operation, token or embedding units, cost estimate and timestamp for billing and monitoring.

## Integrity requirements

- Tenant foreign keys on every tenant-owned table.
- UUID for external identifiers plus database primary keys only where performance warrants.
- Foreign-key constraints and appropriate cascade/restrict policies.
- Unique constraints for membership and tenant-specific display IDs.
- Composite indexes for organization plus status, organization plus priority/deadline and organization plus timestamps.
- Soft deletion fields such as deleted_at.
- Database constraints for valid status values and evidence threshold bounds.
- Migration policy that adds vector columns and indexes without blocking normal operations.
- Retention jobs for audit logs, notifications and deleted attachment objects.

## Tenant isolation test matrix

Every tenant-owned model must test:

- User A cannot list organization B records.
- User A cannot retrieve organization B record by UUID.
- Vector search excludes organization B chunks.
- Signed URL generation rejects organization B objects.
- Audit and usage views remain organization scoped.
- Super Admin access is limited to explicitly authorized platform operations.