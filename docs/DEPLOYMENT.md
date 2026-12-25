# Deployment guide

## Frontend (Vercel)
Deploy `frontend/` to Vercel. Vercel auto-detects Vite (`npm run build`, output `dist`). Set `VITE_API_URL` to the public HTTPS API base ending in `/api` (for example `https://api.example.com/api`). If unset, the UI falls back to `http://localhost:8000/api`, which only works locally.

## Backend and worker
Deploy `backend/` to a container host that supports long-running HTTP downloads, background workers, and FFmpeg (Render, Railway, Fly.io, or a VPS). Run the API with Uvicorn and the worker with:
`celery -A app.workers.celery_app.celery_app worker --loglevel=INFO`

Vercel serverless functions have execution-time, memory, and ephemeral-filesystem limits, so they cannot reliably run `yt-dlp` downloads or the Celery worker.

## Managed services
Provision PostgreSQL and Redis. Set `DATABASE_URL` and `REDIS_URL`. Configure private Cloudflare R2 bucket credentials before enabling the object-storage adapter. The current starter still uses local filesystem storage, so API and worker must share the same persistent volume until that adapter is implemented.

## Secrets
Set a strong random `SECRET_KEY`; never commit `.env`. Restrict `CORS_ORIGINS` to the deployed frontend origin. Configure backups, TLS, logging, alerting, retention, and resource limits.
