# Oracle Cloud Always Free Deployment

This guide deploys TriageStrand on an Oracle Cloud Always Free Ubuntu ARM VM with Docker Compose, PostgreSQL/pgvector, Redis, Nginx, Cloudflare R2, Let's Encrypt, and Celery.

## Architecture

```text
Cloudflare DNS
      |
      v
Oracle VM public IP
      |
Nginx :80/:443
  |--- React frontend
  |--- Django/Daphne API
  |--- Django Channels WebSocket
  |
PostgreSQL + Redis + Celery + Celery Beat
      |
Cloudflare R2
```

## 1. Create Oracle VM

1. Create an Oracle Cloud account.
2. Open **Compute > Instances > Create instance**.
3. Select Ubuntu 24.04 or the newest supported Ubuntu LTS image.
4. Select an **Ampere A1/ARM** shape.
5. Choose **VM.Standard.A1.Flex** and allocate up to 4 OCPUs and 24 GB RAM if available.
6. Create or upload an SSH public key.
7. Create the boot volume, preferably at least 50 GB.
8. Note the VM public IP address.

In Oracle's subnet security list and instance firewall, allow:

- TCP 22: SSH
- TCP 80: HTTP and Let's Encrypt validation
- TCP 443: HTTPS and WebSockets

Do not expose PostgreSQL or Redis publicly.

## 2. Configure DNS

Create an A record in Cloudflare or your DNS provider:

```text
app.example.com -> ORACLE_VM_PUBLIC_IP
```

If using Cloudflare proxying, initially set the record to **DNS only** until the certificate is issued. The proxy can be enabled after HTTPS works.

Use DuckDNS or another dynamic DNS provider only while testing; it is not recommended for a permanent public deployment.

## 3. Install Docker on the VM

Copy the project files to the VM, or clone the repository:

```bash
cd ~
git clone <repository-url> triagestrand
cd triagestrand
chmod +x scripts/setup-oracle-arm.sh scripts/deploy-oracle.sh scripts/backup-postgres.sh
./scripts/setup-oracle-arm.sh
```

Sign out and reconnect if Docker setup requires a new group membership.

Verify:

```bash
docker run --rm hello-world
docker compose version
```

## 4. Create Cloudflare R2 Storage

1. Open Cloudflare **R2 Object Storage**.
2. Create a bucket, for example `triagestrand-files`.
3. Create an R2 API token with read/write access to that bucket.
4. Copy:
   - Account ID
   - Access Key ID
   - Secret Access Key
   - S3 API endpoint
5. Configure public access only if the project is intended to expose objects directly. The project uses private storage and presigned URLs where applicable, so public bucket access is not required.

The R2 endpoint normally resembles:

```text
https://<account-id>.r2.cloudflarestorage.com
```

Set `AWS_S3_REGION_NAME=auto`.

## 5. Create `.env`

```bash
cp .env.example .env
chmod 600 .env
nano .env
```

Generate a Django secret:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
```

Configure at least:

- `DJANGO_DEBUG=false`
- `DJANGO_SECRET_KEY`
- `DJANGO_ALLOWED_HOSTS`
- `CORS_ALLOWED_ORIGINS`
- `POSTGRES_DB`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `DATABASE_URL`
- `REDIS_URL`
- `GEMINI_API_KEY`
- `GEMINI_MODEL`
- `AWS_STORAGE_BUCKET_NAME`
- `AWS_S3_REGION_NAME`
- `AWS_S3_ENDPOINT_URL`
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `LETSENCRYPT_EMAIL`

For a hostname `app.example.com`, the PostgreSQL URL should look like:

```text
postgresql://incident_sense:<password>@postgres:5432/incident_sense
```

Do not commit `.env`.

## 6. Deploy the Application

Point DNS to the VM before running deployment:

```bash
./scripts/deploy-oracle.sh app.example.com
```

The script:

1. Starts PostgreSQL and Redis.
2. Runs Django migrations and collectstatic.
3. Starts Django, Daphne, Celery, Celery Beat, React, and Nginx.
4. Starts an HTTP Nginx configuration for Let's Encrypt validation.
5. Obtains the certificate through ACME HTTP-01.
6. Replaces the Nginx configuration with HTTPS/WSS configuration.

Verify containers:

```bash
docker compose -f docker-compose.prod.yml ps
```

Verify logs:

```bash
docker compose -f docker-compose.prod.yml logs --tail=100 backend
docker compose -f docker-compose.prod.yml logs --tail=100 nginx
docker compose -f docker-compose.prod.yml logs --tail=100 celery
```

Test endpoints:

```bash
curl -I https://app.example.com/
curl -I https://app.example.com/api/docs/
```

## 7. Certificate Renewal

The Compose certbot service renews certificates periodically. To force renewal:

```bash
docker compose -f docker-compose.prod.yml run --rm --entrypoint certbot certbot renew --dry-run
```

After successful renewal, reload Nginx:

```bash
docker compose -f docker-compose.prod.yml exec nginx nginx -t
docker compose -f docker-compose.prod.yml exec nginx nginx -s reload
```

## 8. Database Backups

Create a backup:

```bash
export POSTGRES_USER=incident_sense
export POSTGRES_DB=incident_sense
./scripts/backup-postgres.sh
```

Backups are stored in `./backups` and gzip-compressed. The script deletes backups older than 14 days.

Create a daily cron entry:

```bash
crontab -e
```

```cron
0 3 * * * cd /home/ubuntu/triagestrand && POSTGRES_USER=incident_sense POSTGRES_DB=incident_sense ./scripts/backup-postgres.sh >> ./backups/backup.log 2>&1
```

Restore a backup manually:

```bash
BACKUP=./backups/incident-sense-YYYYMMDD-HHMMSS.sql.gz
gunzip -c "$BACKUP" | docker compose -f docker-compose.prod.yml exec -T postgres psql -U incident_sense -d incident_sense
```

Copy important database backups outside Oracle Cloud and test restoration periodically.

## 9. Oracle Security Checklist

- Enable an Oracle subnet security rule for only ports 22, 80, and 443.
- Disable password SSH authentication.
- Use SSH key authentication.
- Keep PostgreSQL and Redis without published host ports.
- Run automatic Ubuntu security updates.
- Restrict `.env` permissions to `chmod 600 .env`.
- Restrict R2 API credentials to the required bucket.
- Use unique, strong database and Django secrets.
- Add rate limiting and monitoring before exposing public registration.
- Set an Oracle/Cloudflare alert for disk, CPU, memory, and VM state.
- Export database backups to Cloudflare R2 or another external provider.

## 10. Updating the Deployment

```bash
cd ~/triagestrand
git pull
./scripts/deploy-oracle.sh app.example.com
```

For migrations specifically:

```bash
docker compose -f docker-compose.prod.yml run --rm backend python manage.py migrate --noinput
```

## 11. Known Deployment Requirement

The frontend now uses relative `/api/v1` and same-host WebSocket URLs in production. The VM must therefore be proxied through Nginx instead of opening port 8000 directly.

A real DNS hostname is required for valid public Let's Encrypt certificates. An IP-address-only deployment cannot receive a normal public certificate.
