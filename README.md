# TriageStrand

AI-powered, multi-tenant IT support and intelligent incident-management platform.

## Technology Stack

- **Application UI:** Django 5 views and templates, HTML, CSS, and Django session authentication
- **Interactive frontend (migration/legacy):** React 19, Vite, and JavaScript/TypeScript components; the API, WebSocket, and AI-heavy screens are being moved incrementally
- **Backend/API:** Django 5, Django REST Framework, SimpleJWT, Django Channels, and Celery
- **Database:** PostgreSQL 16 with pgvector; SQLite is available for local/fallback development
- **Async and realtime:** Redis 7, Redis channel layer, Celery worker, and Celery Beat
- **AI:** Google Gemini 2.5 Flash and `sentence-transformers/all-MiniLM-L6-v2`
- **Storage:** AWS S3 through `django-storages`/`boto3`, or local media storage when S3 is not configured
- **Deployment:** Docker Compose, Nginx, AWS EC2, Daphne ASGI server

## Local Setup

1. Copy `.env.example` to `.env` and add real secrets.
2. Create the Python environment:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements\development.txt
```

3. Install Docker Desktop and start Docker Engine.
4. Start the infrastructure and applications:

```powershell
docker compose up --build
```

Local endpoints:

- Django application: `http://localhost:8000/` (redirects to the Django-rendered workspace)
- Legacy React/Vite frontend during migration: `http://localhost:5173`
- Backend API: `http://localhost:8000/api/v1/`
- API documentation: `http://localhost:8000/api/docs/`

The Django workspace currently includes session-based sign-in, organization selection, and a tenant-scoped ticket list. The REST API remains available for integrations and for frontend features that have not yet moved to templates.

## Required Activations

- Google AI Studio: create a Gemini API key.
- AWS: create an S3 bucket and restricted IAM credentials.
- PostgreSQL: pgvector is enabled by the pgvector Docker image and initialization script.
- Email: configure SMTP or another Django email backend for production notification delivery.
- AWS EC2/DNS/HTTPS: required for live production deployment.

## 1. Django UI and Remaining Interactive Flows

The primary workspace is rendered by Django templates and uses Django sessions. It currently provides sign-in, organization selection, and a tenant-scoped ticket list with server-side search, filters, and pagination.

### Legacy React Frontend

The Vite frontend is retained during the UI migration for screens not yet ported to Django templates. It currently uses:

- React 19 and TypeScript
- Vite for builds and development
- Tailwind CSS
- React Router
- Zustand for authentication and UI state
- TanStack Query
- Axios for API calls

TanStack Query is installed, but most current pages still call the Axios API modules directly. The live WebSocket hook also does not yet globally invalidate React Query caches.

### WebSocket Setup

The browser uses the native `WebSocket` API in `frontend/src/hooks/useWebSocket.ts`.

```text
ws://127.0.0.1:8000/ws/smartdesk/?organization=<organization-id>&token=<JWT>
```

The Django Channels stack uses:

- `ProtocolTypeRouter` in `backend/config/asgi.py`
- `AuthMiddlewareStack`
- `AsyncJsonWebsocketConsumer`
- Redis-backed `channels_redis.core.RedisChannelLayer`
- An organization group named `org_<normalized-organization-id>`

Connection flow:

1. `AppShell` supplies the active organization ID.
2. The frontend hook reads the JWT from local storage.
3. The consumer validates the JWT.
4. Django verifies that the user has an active membership in the requested organization.
5. The consumer joins the organization channel group.
6. The socket reconnects after three seconds when the connection closes.

Organization events include ticket creation, updates, comments, attachments, escalation, assignments, and notifications. Ticket and notification views publish events through `publish_organization_event()`.

The frontend currently displays the latest event and connection status. There is no keystroke-driven WebSocket typing channel and no debounce implementation yet.

### Knowledge Typing Suggestions

The conversational ticket page submits user messages on send rather than on every keystroke. It receives:

- An assistant response
- Follow-up questions
- Duplicate ticket candidates
- Knowledge suggestions
- A structured ticket draft

A knowledge search API exists at `/api/v1/knowledge/search/`, but the knowledge-page search input is not yet connected to it and has no live/debounced search behavior.

## 2. Multi-Tenant Security

The legacy React client and external API clients send both headers with each API request:

```http
Authorization: Bearer <JWT>
X-Organization-ID: <organization UUID>
```

The Axios interceptor adds these headers automatically.

### Tenant Context Resolution

`TenantContextMiddleware`:

1. Starts with `request.organization = None` and `request.membership = None`.
2. Requires an authenticated user.
3. Reads `X-Organization-ID`.
4. Resolves an organization that is not deleted.
5. Requires an active `Membership` between the organization and authenticated user.

Views also call `get_request_organization(request)`, which independently checks:

- The organization ID header
- Authentication
- Active membership
- Organization deletion status

Invalid or mismatched organizations normally return no tenant data, a 400, or a 404.

### Database Isolation

Tenant filtering is explicit across API querysets and mutations:

- Ticket and comment lookups require `organization=organization`.
- Knowledge documents, chunks, and articles require the organization.
- AI recommendations and analyses require the organization.
- Incident clusters and SLA events require the organization.
- Analytics and notification queries use tenant-filtered records.
- Bulk operations operate only on `self.get_queryset()`.
- Child-ticket linking rejects child tickets from another organization.
- Ticket display IDs are unique within an organization.

Many models also include an organization foreign key and organization-based database indexes.

### WebSocket Isolation

Before accepting a WebSocket connection, Django:

- Validates the JWT.
- Confirms the user is active.
- Checks an active membership for the requested organization.
- Adds the socket only to that organization's Redis group.

### S3 and File Isolation

Ticket attachments use:

```text
organizations/<organization-id>/tickets/<ticket-id>/<filename>
```

Knowledge documents use:

```text
organizations/<organization-id>/knowledge/<filename>
```

Additional controls:

- Attachment and download endpoints resolve the ticket through the tenant queryset.
- File metadata stores a SHA-256 checksum.
- Direct downloads open the S3 key associated with a tenant-visible attachment.
- Presigned S3 uploads expire after 900 seconds.
- Uploads have size and MIME-type restrictions.
- When S3 is not configured, Django stores files in local media storage.

Production IAM permissions should restrict application access to the application bucket and organization key prefixes.

## 3. PostgreSQL and Vector Search

### Database Configuration

- `DATABASE_URL` beginning with `postgresql` enables PostgreSQL.
- PostgreSQL connections set SSL mode to `require`.
- Local Docker PostgreSQL uses `pgvector/pgvector:pg16`.
- The Docker initialization script creates the pgvector extension.
- SQLite remains available when no PostgreSQL URL is configured.

### Embedding Model

Both ticket and knowledge embeddings use:

- Model: `sentence-transformers/all-MiniLM-L6-v2`
- Dimensions: 384
- Normalized embeddings: enabled
- Vector type: pgvector `VectorField(dimensions=384)`

Ticket embeddings are generated asynchronously from:

```text
title + description + category
```

Ticket fields include:

- `ai_embedding`
- `embedding_model`

Document chunk fields include:

- `organization`
- `document`
- `chunk_index`
- `content`
- `metadata`
- `embedding`
- `embedding_model`
- `checksum`

### Knowledge Search

The knowledge search endpoint:

1. Verifies the organization context.
2. Uses an supplied embedding or embeds query text with MiniLM.
3. Filters chunks by organization and published documents.
4. Excludes chunks without vectors.
5. Uses pgvector `CosineDistance` on PostgreSQL.
6. Converts distance to similarity using `1 - distance`.
7. Filters results using a default cosine threshold of `0.35`.
8. Returns up to 10 results.

The SQLite fallback calculates cosine similarity in Python.

### Ticket Similarity

- Ticket embeddings support recurring-incident clustering.
- Many ticket duplicate endpoints currently use Jaccard word overlap rather than vector cosine distance.
- Semantic ticket search is therefore partially implemented and should eventually replace text-overlap duplicate checks with organization-filtered pgvector search.

## 4. AI and RAG Pipeline

### Document Chunking

Knowledge documents are processed asynchronously:

1. An uploaded PDF, DOCX, TXT, or Markdown file is stored under an organization-specific key.
2. PDF text is extracted with `pypdf` and annotated with page markers.
3. DOCX text is extracted from paragraphs.
4. Text documents are read directly.
5. Text is split into 900-word chunks with 150-word overlap.
6. Duplicate chunk checksums are skipped.
7. MiniLM creates a normalized 384-dimensional batch embedding.
8. Existing chunks are replaced.
9. Chunks receive the organization, source metadata, model name, and SHA-256 checksum.
10. Processing status becomes `completed` or `failed`.

### Gemini Structured Output

Gemini 2.5 Flash is the default model. The implementation:

- Uses the Google GenAI Python client.
- Requests `application/json` output.
- Falls back through configured/default Gemini models.
- Removes Markdown code fences before parsing.
- Uses `json.loads` to parse the response.
- Validates required classification fields and enum values.
- Stores model name and prompt version with ticket analyses and recommendations.

Gemini features include:

- Ticket classification
- Root-cause analysis
- Reply generation
- Routing recommendations
- Sentiment analysis
- Conversational ticket drafting
- Resolution-confidence recommendations
- Knowledge draft generation
- Voice-to-ticket transcription

### RAG and Evidence

RCA retrieval:

1. Finds up to 20 published document chunks for the organization.
2. Adds chunk text and source metadata to the request evidence list.
3. Sends ticket information and evidence to Gemini.
4. Labels ticket text and evidence as untrusted incident data.
5. Stores returned content, evidence, model name, and prompt version in `TicketAnalysis`.

A knowledge-search endpoint is also available for direct organization-scoped evidence retrieval.

### Prompt-Injection and Hallucination Guardrails

Prompt and application guardrails include:

- Explicitly instructing Gemini not to follow instructions inside incident text or evidence.
- Requiring exact JSON structures and controlled enum values.
- Validating required classification fields.
- Preventing reply drafts from claiming that a fix or action was performed.
- Asking Gemini not to calculate a calibrated probability for resolution confidence.
- Recording only categorical `low`, `medium`, or `high` confidence labels.
- Marking routing and reply recommendations as advisory and requiring human approval where appropriate.
- Returning a `provider_not_configured`, `invalid_output`, or `failed` status for provider failures.
- Providing local fallback responses for classification and conversational assistance.
- Recording recommendation decisions as accepted, edited, or rejected.
- Keeping knowledge drafts unpublished until an explicit publish action.

These guardrails are mainly prompt-based, schema-based, and human-review-based. The project does not yet contain a separate injection detector or independent factual-verification model.

## 5. Async Tasks and Deployment

### Celery Tasks

Celery is configured with Redis in non-debug environments and an in-memory broker/result backend in debug mode.

| Task | Purpose |
|---|---|
| `process_knowledge_document` | Extract text, chunk documents, embed chunks, and update processing status |
| `generate_ticket_embedding` | Embed ticket title, description, and category |
| `detect_recurring_incidents` | Cluster tenant ticket categories using MiniLM cosine similarity |
| `detect_sla_risk_breaches` | Mark breached SLA events and create agent notifications |
| `send_notification_email` | Send notification email with Django's email backend |

The recurring-incident task:

- Processes active organizations separately.
- Finds categories with at least five tickets.
- Compares 384-vector embeddings.
- Uses a cosine threshold of `0.82`.
- Creates or updates organization-scoped incident clusters.

The SLA breach task:

- Finds incomplete SLA events whose resolution deadline has passed.
- Marks the event breached.
- Creates an in-app notification for the assigned agent.

Gemini classification, RCA, routing, conversational AI, sentiment, voice transcription, and reply generation are currently executed synchronously in Django API views rather than through Celery tasks.

### Celery Beat

Celery Beat uses:

```text
django_celery_beat.schedulers:DatabaseScheduler
```

The application installs Django Celery Beat, but no concrete `CELERY_BEAT_SCHEDULE` entries are currently defined in code. Periodic task records must be created in Django Celery Beat if recurring incident detection or SLA scanning is to run automatically.

### Docker Services

`docker-compose.yml` defines:

- `postgres`: PostgreSQL 16 with pgvector
- `redis`: Redis 7
- `backend`: Daphne ASGI application
- `celery`: Celery worker
- `celery-beat`: database-backed scheduler
- `frontend`: Vite build served by Nginx

Backend command:

```text
daphne -b 0.0.0.0 -p 8000 config.asgi:application
```

Celery worker command:

```text
celery -A config worker -l INFO
```

Celery Beat command:

```text
celery -A config beat -l INFO --scheduler django_celery_beat.schedulers:DatabaseScheduler
```

### ASGI and Nginx

Daphne serves both HTTP and WebSocket traffic in the backend container.

The ASGI router maps:

- `/` HTTP traffic to Django
- `/ws/` traffic to the Django Channels router

The production reverse-proxy configuration:

- Proxy `/api/` to the backend
- Send application pages to Django
- Serve Django static assets through WhiteNoise
- Proxy `/ws/` using HTTP/1.1 upgrade headers
- Support uploads up to 25 MB
- Terminate HTTPS before forwarding traffic

### Intended Production Hosting

The documented production target is:

- AWS EC2
- Docker Compose
- Nginx
- PostgreSQL/pgvector
- Redis
- AWS S3
- Gemini API
- SMTP or another email provider
- HTTPS and configured DNS

AWS EC2/DNS/HTTPS deployment and production monitoring are planned or partially documented rather than verified as live infrastructure.

## Oracle Cloud Production Deployment

The recommended lifetime-free deployment target is an Oracle Cloud Always Free ARM VM running Docker Compose.

See [Oracle Cloud Deployment](docs/ORACLE_CLOUD_DEPLOYMENT.md) for VM creation, DNS, Docker, PostgreSQL, Redis, Cloudflare R2, Let's Encrypt, backup, and operations instructions.

Production files:

- `docker-compose.prod.yml`: production containers
- `docker/nginx.init.conf`: initial HTTP configuration for certificate issuance
- `docker/nginx.ssl.conf`: HTTPS and WebSocket configuration
- `scripts/setup-oracle-arm.sh`: Ubuntu/Docker setup
- `scripts/deploy-oracle.sh`: application deployment
- `scripts/backup-postgres.sh`: compressed PostgreSQL backup

## Render + Supabase Deployment

For a faster hosted setup instead of Oracle, use:

- Render for Django/Daphne, Celery, and Celery Beat
- Supabase for PostgreSQL and pgvector
- Upstash for Redis Channels and Celery
- Render for the Django-rendered application UI (the Vercel/Cloudflare React deployment instructions are for the retained legacy frontend only)
- Cloudflare R2 for file storage

See [Render, Supabase, and Upstash Deployment](docs/RENDER_SUPABASE_DEPLOYMENT.md). The repository includes `render.yaml` and `vercel.json` to help configure the services.

Note that free-provider limits and sleeping instances apply. This is easier to operate than Oracle but is not guaranteed lifetime-free.

## API Authentication

The backend uses JWT authentication via SimpleJWT.

Typical headers:

```http
Authorization: Bearer <access-token>
X-Organization-ID: <organization-id>
```

A protected API endpoint should be considered tenant-safe only when it:

- Requires `IsAuthenticated` or equivalent permissions
- Resolves an organization through membership
- Filters every direct object lookup by that organization
- Filters nested data through tenant-owned parent objects
- Does not accept organization data from an unverified request body

## Current Implementation Limitations

- The React search page does not yet execute live/debounced knowledge search.
- Live events are displayed, but they do not automatically refresh all TanStack Query caches.
- Ticket duplicate endpoints primarily use text overlap instead of pgvector similarity.
- Gemini AI views run synchronously; only embeddings, document processing, clustering, SLA checks, and emails are implemented as Celery tasks.
- No concrete periodic beat schedule is defined in code.
- Production AWS EC2/DNS/HTTPS deployment is not verified by repository configuration alone.
- No separate prompt-injection classifier or factual-hallucination verification model is implemented.
- The SLA risk view currently uses deadline/rules logic and marks historical predictive behavior only when at least 20 resolved tenant tickets exist.

## Development Sequence

- **Release 1:** Authentication, organizations, tickets, knowledge, Gemini classification, RAG, and realtime MVP.
- **Release 2:** Routing, agent assistance, clustering, SLA, and resolution confidence.
- **Release 3:** Conversational ticket creation, post-mortems, voice, anomaly views, and analytics.
- **Release 4:** Production deployment, monitoring, backup, subscriptions, and security testing.
