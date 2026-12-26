# TriageStrand Architecture

```text
Browser
        |
        v
Django templates + HTML/CSS (server-rendered workspace)
        |                               \
        |                                React islands (optional, for highly interactive flows)
        v
Django views + Django REST API + session auth / JWT API auth + Django Channels
        |-- Celery workers --> Redis
        |-- Gemini API
        |-- MiniLM embeddings
        v
PostgreSQL + pgvector
        |
        v
AWS S3 documents and attachments
```

## UI migration status

The Django-rendered workspace is the primary application entry point. Its sign-in uses Django sessions, its organization selector validates active memberships, and its ticket list queries are scoped to the selected organization. The legacy Vite/React UI remains in the repository during the incremental migration; interactive flows such as AI chat, voice capture, and live notifications can be brought over as React islands after the server-rendered workflows are complete. The REST API and JWT authentication remain available for API clients.

## Security boundary

Every database query and vector retrieval must include organization/tenant filters. Authentication and permissions must be enforced at API and WebSocket layers. AI-generated content is advisory until a human approves or verifies it.

## Required implementation sequence

1. Tenant and membership models
2. Authentication and RBAC
3. Ticket lifecycle and history
4. Knowledge document ingestion and RAG
5. Gemini classification and RCA
6. Real-time notifications and Celery jobs
7. Analytics and advanced differentiators
8. Testing, deployment and handover
