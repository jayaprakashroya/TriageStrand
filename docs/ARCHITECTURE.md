# TriageStrand Architecture

```text
React + TypeScript
        |
        v
Django REST API + SimpleJWT + Django Channels
        |\n        |-- Celery Worker --> Redis
        |-- Gemini API
        |-- MiniLM Embeddings
        v
PostgreSQL + pgvector
        |
        v
AWS S3 documents and attachments
```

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
