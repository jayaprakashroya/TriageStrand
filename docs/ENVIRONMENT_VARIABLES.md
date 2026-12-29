# Environment Variables

Use this as the deployment checklist for TriageStrand. Set backend values in **Render → your Web Service → Environment** and frontend values in **Vercel → Project → Settings → Environment Variables**. Replace every `<...>` placeholder with the real value from your own services. Do not commit real secrets to GitHub.

## Backend: Render Web Service

The backend service should use the repository root as its Root Directory (leave the field blank) so Render builds with the root `Dockerfile`.

### Required for production

| Variable | Value / how to obtain it |
|---|---|
| `DJANGO_DEBUG` | `false` |
| `DJANGO_SECRET_KEY` | Generate a long, random secret in Render. Keep it private and stable. |
| `DATABASE_URL` | The pooled PostgreSQL connection URL from Neon (or your managed PostgreSQL provider). Keep Neon's `sslmode=require` and `channel_binding=require` parameters. Enter it as a secret in Render; do not commit it. Do not use SQLite for production. |
| `REDIS_URL` | The internal connection URL from Render Key Value (Redis-compatible), or your Redis provider. Use the URL/scheme the provider supplies. |
| `CORS_ALLOWED_ORIGINS` | Exact public Vercel origin, e.g. `https://your-project.vercel.app` (no trailing slash or path). Add any custom frontend origin, comma-separated. |

Render supplies `RENDER_EXTERNAL_HOSTNAME` automatically. Django reads that host automatically; normally you do not need to set it yourself.

### Optional: AI features

| Variable | Value / how to obtain it |
|---|---|
| `GEMINI_API_KEY` | API key from Google AI Studio. Leave unset if AI features are not needed. |
| `GEMINI_MODEL` | Optional model name; default is `gemini-2.5-flash`. |

### Optional: uploaded file storage

Configure these only if using Supabase Storage's S3-compatible API. Create the bucket first. The endpoint typically looks like `https://<project-ref>.storage.supabase.co/storage/v1/s3`.

| Variable | Value / how to obtain it |
|---|---|
| `SUPABASE_STORAGE_BUCKET_NAME` | Existing storage bucket name. |
| `SUPABASE_S3_ENDPOINT_URL` | S3-compatible endpoint from Supabase. |
| `SUPABASE_S3_REGION` | Usually `us-east-1` for Supabase S3 compatibility. |
| `SUPABASE_S3_ACCESS_KEY_ID` | S3 access key from Supabase Storage settings. |
| `SUPABASE_S3_SECRET_ACCESS_KEY` | Matching S3 secret key. Keep private. |
| `SUPABASE_S3_SIGNATURE_VERSION` | Usually `s3v4` (the application default). |
| `SUPABASE_S3_ADDRESSING_STYLE` | Usually `path` (the application default). |

Alternatively, for AWS S3 or Cloudflare R2, use the `AWS_*` names instead: `AWS_STORAGE_BUCKET_NAME`, `AWS_S3_REGION_NAME`, `AWS_S3_ENDPOINT_URL`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_S3_SIGNATURE_VERSION`, and `AWS_S3_ADDRESSING_STYLE`. Do not set both provider families unless you intend the Supabase-prefixed value to take precedence.

### Optional: email/SMTP

Set these if the app must send email. For example, obtain the SMTP host, port, username, password, and TLS requirements from your email provider.

| Variable | Value / how to obtain it |
|---|---|
| `EMAIL_BACKEND` | `django.core.mail.backends.smtp.EmailBackend` |
| `EMAIL_HOST` | SMTP host from your provider. |
| `EMAIL_PORT` | Usually `587` for STARTTLS, but use your provider's value. |
| `EMAIL_USE_TLS` | `true` if required by your provider; otherwise `false`. |
| `EMAIL_HOST_USER` | SMTP username. |
| `EMAIL_HOST_PASSWORD` | SMTP password or app password. Keep private. |
| `DEFAULT_FROM_EMAIL` | Sender address verified with your provider, e.g. `support@your-domain.com`. |

### Optional: custom domain and logging

| Variable | Value / how to obtain it |
|---|---|
| `DJANGO_ALLOWED_HOSTS` | Comma-separated backend hostnames only (no scheme/path), e.g. `api.example.com`. Render's assigned hostname is added automatically. Set this when using a custom backend domain or a non-Render host. |
| `LOG_LEVEL` | Logging level such as `INFO` or `WARNING`; default is `INFO`. |

## Frontend: Vercel

Set these in Vercel for each environment you deploy (Production and Preview as needed). Vite embeds them into the build, so redeploy after changing either value.

| Variable | Value |
|---|---|
| `VITE_API_BASE_URL` | `https://<your-render-service>.onrender.com/api/v1` — use your actual backend URL and keep `/api/v1` at the end. |
| `VITE_WS_HOST` | `<your-render-service>.onrender.com` — hostname only, without `https://`, path, or trailing slash. |

Do not put backend secrets, database credentials, Redis URLs, SMTP passwords, or AI API keys in Vercel. Frontend variables are public in the built site.

## Local `.env` reference (do not commit secrets)

The Django settings load a `.env` file from the repository root for local development. This is a reference only; on Render and Vercel, enter values in their dashboards. Keep the real `.env` out of Git.

```env
# Backend: replace placeholders with real local/development service values.
DJANGO_DEBUG=true
DJANGO_SECRET_KEY=replace-with-a-local-only-secret
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=postgresql://<user>:<password>@<host>:<port>/<database>
REDIS_URL=redis://127.0.0.1:6379/0
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

# Optional AI
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.5-flash

# Optional Supabase S3-compatible file storage
SUPABASE_STORAGE_BUCKET_NAME=
SUPABASE_S3_ENDPOINT_URL=
SUPABASE_S3_REGION=us-east-1
SUPABASE_S3_ACCESS_KEY_ID=
SUPABASE_S3_SECRET_ACCESS_KEY=
SUPABASE_S3_SIGNATURE_VERSION=s3v4
SUPABASE_S3_ADDRESSING_STYLE=path

# Optional SMTP email
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=
EMAIL_PORT=587
EMAIL_USE_TLS=true
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
DEFAULT_FROM_EMAIL=support@example.com

# Optional logging
LOG_LEVEL=INFO
```

Do not use the example database URL in production. A production deployment must use a real persistent PostgreSQL service and a real Redis service. After setting production values, deploy the backend, run `python manage.py migrate --noinput` in the Render Shell, then set the actual backend URL in Vercel and redeploy the frontend.
