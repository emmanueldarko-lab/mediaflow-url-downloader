# Deployment guide

## Vercel (frontend + URL-download functions)
Deploy the repository root to Vercel. Root `vercel.json` builds `frontend/` (output `frontend/dist`) and deploys the Python functions in `api/`:
- `POST /api/videos/metadata` — video details and quality presets
- `GET|POST /api/videos/download` — streamed MP4/MP3 response (streaming avoids the 4.5 MB standard response cap)

On any non-local origin the frontend defaults to same-origin `/api`, so anonymous URL downloads work on Vercel with no extra configuration. Accounts, saved history, and file conversion need a persistent backend; set `VITE_API_URL` to `https://api.example.com/api` to switch the frontend to a hosted FastAPI backend instead.

## Backend and worker
Deploy `backend/` to a container host that supports long-running HTTP downloads, background workers, and FFmpeg (Render, Railway, Fly.io, or a VPS). Run the API with Uvicorn and the worker with:
`celery -A app.workers.celery_app.celery_app worker --loglevel=INFO`

The serverless functions have no persistent database and cannot run the Celery worker; they are intentionally limited to anonymous URL downloads.

## Managed services
Provision PostgreSQL and Redis. Set `DATABASE_URL` and `REDIS_URL`. Configure private Cloudflare R2 bucket credentials before enabling the object-storage adapter. The current starter still uses local filesystem storage, so API and worker must share the same persistent volume until that adapter is implemented.

## Secrets
Set a strong random `SECRET_KEY`; never commit `.env`. Restrict `CORS_ORIGINS` to the deployed frontend origin. Configure backups, TLS, logging, alerting, retention, and resource limits.
