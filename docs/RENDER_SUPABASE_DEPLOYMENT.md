# Render + Neon + Upstash Deployment

> Django is deployed as an API/backend service. The React frontend is deployed separately; Django does not serve the product UI or its templates.

This deployment is easier than Oracle, but is not lifetime-free. Free services may sleep, expire, have usage limits, or require later upgrades.

## Architecture

```text
Vercel or Cloudflare Pages (React frontend)
        |
        v
Render Django/Daphne Web Service
        |\
        | +-- Neon PostgreSQL + pgvector
        | +-- Upstash Redis for Channels and Celery
        | +-- Cloudflare R2 for files
        +-- Gemini API

Optional Render Celery Worker and Beat services (add after the web app deploys)
```

## Services to Create

1. Neon project for PostgreSQL and pgvector.
2. Upstash database for Redis.
3. Cloudflare R2 bucket and API token.
4. Render account for the Django web service. Celery worker services are optional and can be added later.
5. Vercel account or Cloudflare Pages project for React.
6. Gemini API key.
7. Optional SMTP account.

## 1. Neon PostgreSQL

Create a Neon project and copy its pooled PostgreSQL connection string from the Neon dashboard. Use the pooled host for a Render deployment and retain the complete query string, including `sslmode=require` and any `channel_binding` option supplied by Neon.

Enable pgvector in the Neon SQL Editor before the first deployment:

```sql
create extension if not exists vector;
```

If the extension is unavailable, enable it for the Neon project before deploying; the Django migrations use PostgreSQL's `vector` extension.

The direct-connection `DATABASE_URL` format resembles:

```text
postgresql://<user>:<password>@<project>-pooler.<region>.aws.neon.tech/<database>?sslmode=require
```

Django enforces SSL for PostgreSQL connections. Never put the connection string or its password in `render.yaml`, source files, screenshots, or commits. The URL shared for this deployment has been exposed in chat; rotate the Neon database password and use the replacement URL in Render.

The container applies Django migrations automatically at startup. The existing migration creates or enables pgvector; ensure the extension is available to the database user before deploying.

## 2. Upstash Redis

Create a Redis database in the region closest to Render.

Copy the TLS Redis URL. It usually resembles:

```text
rediss://default:<password>@<host>:6379
```

Use this value for:

- `REDIS_URL`
- Channels Redis
- Celery broker
- Celery result backend

## 3. Optional S3-Compatible File Storage

File storage is optional for API startup. Configure a private S3-compatible bucket (Supabase Storage, Cloudflare R2, or AWS S3) if uploads need durable remote storage.

For Supabase Storage, create S3 access keys in the provider dashboard.

Required values:

```text
SUPABASE_STORAGE_BUCKET_NAME
SUPABASE_S3_ENDPOINT_URL
SUPABASE_S3_REGION=us-east-1
SUPABASE_S3_ACCESS_KEY_ID
SUPABASE_S3_SECRET_ACCESS_KEY
SUPABASE_S3_SIGNATURE_VERSION=s3v4
SUPABASE_S3_ADDRESSING_STYLE=path
```

These are Supabase Storage S3 credentials, not AWS credentials. The application maps them to the AWS-named options expected by its S3-compatible storage library.

For Supabase Storage, the endpoint normally resembles:

```text
https://PROJECT_REF.storage.supabase.co/storage/v1/s3
```

Create the bucket before uploading files. Public bucket access is not required; application downloads use the private S3-compatible backend. File storage can be in a different project/provider from the Neon database.

Cloudflare R2 and AWS S3 remain optional alternatives supported through the existing `AWS_STORAGE_BUCKET_NAME`, `AWS_S3_REGION_NAME`, and `AWS_S3_ENDPOINT_URL` settings.

## 4. Render Backend

A `render.yaml` blueprint provisions the Django API web service. Neon PostgreSQL, Redis, and optional file storage are external services and must be configured separately.

Before deployment:

1. Push the repository to GitHub or GitLab.
2. Open Render.
3. Select **New > Blueprint**.
4. Connect the repository.
6. Apply `render.yaml`.
7. In the Render service's environment settings, set `DATABASE_URL` to the rotated Neon pooled connection string and set `REDIS_URL` to a reachable TLS Redis URL. These values are marked `sync: false` in the Blueprint so credentials are not committed.
8. Render generates `DJANGO_SECRET_KEY` automatically and Django reads Render's assigned hostname automatically. If you add a custom backend domain, add its hostname (without scheme or path) to `DJANGO_ALLOWED_HOSTS`.
9. Provide valid Gemini, optional S3 storage, and SMTP credentials to enable the corresponding AI, upload, and email features.

Example environment values:

```text
DATABASE_URL=postgresql://<rotated-neon-credentials>@<pooled-neon-host>/<database>?sslmode=require&channel_binding=require
REDIS_URL=rediss://...
GEMINI_API_KEY=...
SUPABASE_STORAGE_BUCKET_NAME=triagestrand-files
SUPABASE_S3_ENDPOINT_URL=https://PROJECT_REF.storage.supabase.co/storage/v1/s3
SUPABASE_S3_ACCESS_KEY_ID=...
SUPABASE_S3_SECRET_ACCESS_KEY=...
EMAIL_HOST=smtp.example.com
EMAIL_HOST_USER=...
EMAIL_HOST_PASSWORD=...
DEFAULT_FROM_EMAIL=support@example.com
```

`DATABASE_URL` must be the Neon pooled connection string. Set it in Render's dashboard after rotating the exposed password; do not copy the example or real credentials into repository files. The bucket and S3 credentials enable durable file uploads, `GEMINI_API_KEY` enables Gemini-powered features, and SMTP settings enable outgoing email. The Blueprint sets `CORS_ALLOWED_ORIGINS=https://triage-strand.vercel.app`; change it to the exact deployed frontend origin if different.

Render builds from the repository root using the root-level `Dockerfile`, which installs backend requirements from `backend/requirements/base.txt`, copies the backend into the image, collects static files, and runs Daphne. The `backend/Dockerfile` remains available for the local Docker Compose setup.

The container applies database migrations automatically before Daphne starts. Confirm the Neon URL and Redis URL are configured and the `vector` extension is enabled before deploying; the health check verifies database connectivity. Static files are collected during the image build for Django admin/API documentation only.

A free web service may sleep after inactivity. This can affect API startup and WebSocket availability.

## 5. Optional Render Celery Services

The Blueprint does not create workers. The Django web service can serve the UI and synchronous requests without them, but queued background jobs (such as document processing and embedding generation) will not be consumed until a worker is deployed. Add these services later if your Render plan has capacity:

- `triagestrand-celery`: Celery worker
- `triagestrand-celery-beat`: Database-backed Celery Beat scheduler

When adding the services, use the same `DATABASE_URL`, `REDIS_URL`, and `DJANGO_SECRET_KEY` as the web service.

Before relying on Celery:

- Configure the same JWT/Django secret on all backend and worker services.
- Configure R2/Gemini values on services that need them.
- Confirm the worker connects to Upstash.

## 6. Vercel Frontend

In Vercel, import the repository and set **Root Directory** to `frontend`. Keep the Vercel project connected to the branch you want to deploy (`main` for production or the feature branch for a preview). Set the build command to `npm run build` and output directory to `dist`.

1. Import the repository.
2. Set **Root Directory** to `frontend`.
3. Set **Framework Preset** to Vite.
4. Set build command to `npm run build`.
5. Set output directory to `dist`.

In Vercel Project Settings → Environment Variables, add these exact values (also listed in `frontend/.env.production.example`). Use the actual Render hostname; the API URL must be absolute when the frontend is hosted separately. The application reads `VITE_WS_HOST` (not `VITE_WS_BASE_URL`):

```text
VITE_API_BASE_URL=https://triagestrand-6.onrender.com/api/v1
VITE_WS_HOST=triagestrand-6.onrender.com
```

Replace the example hostnames with the exact service hostnames Render and Vercel assign to your projects. Add these variables in Vercel project settings for Production, Preview, and Development as needed, then redeploy. A template is available at `frontend/.env.production.example`; never commit real secrets.

`frontend/vercel.json` configures React Router fallback routes when `frontend` is the Vercel root directory.

After the first Vercel deployment, set Render's `CORS_ALLOWED_ORIGINS` to the exact frontend origin (scheme and hostname only, no path), including any custom frontend domain. Set `DJANGO_ALLOWED_HOSTS` to backend hostnames only (no scheme or path), then redeploy the Render services.

## 7. Gemini

Set:

```text
GEMINI_API_KEY=<key>
GEMINI_MODEL=gemini-2.5-flash
```

Gemini free quotas are provider-dependent and should be checked regularly.

## 8. SMTP

Set the SMTP host, port, username, password, and sender address on the backend and worker if email delivery is required.

## 9. DNS and HTTPS

Render and Vercel provide HTTPS automatically.

If using a custom domain:

1. Add it in Render and Vercel.
2. Create their required DNS records.
3. Add the custom frontend URL to Django CORS settings.
4. Add the backend Render hostname or custom domain to Django allowed hosts.

## 10. Deployment Verification

Check:

```text
Frontend loads
Login works
API returns no CORS errors
Organization switching works
Ticket creation works
WebSocket connects
Celery worker is online
Celery Beat starts
pgvector migration succeeds
R2 upload/download works
Email delivery works
```

## Important Free-Plan Limitations

- Render free web and worker services may sleep or stop.
- Render free workers can have limited runtime and usage.
- Supabase free database limits, inactivity behavior, and storage limits apply.
- Upstash Redis free limits apply.
- R2 free storage limits apply; egress rules and provider changes may apply.
- Gemini free quotas apply.
- Vercel free usage limits apply.

Rotate the existing local/API credentials before production deployment. The repository should never contain real `.env` values.
