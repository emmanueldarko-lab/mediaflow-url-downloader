# MediaFlow — URL Video Downloader

A URL-only YouTube and Facebook video/audio downloader with an optional authenticated media-conversion workspace.

Paste a YouTube or Facebook link, preview the video, choose H.264 MP4 quality (best / up to 1080p / 720p / 480p / 360p) or MP3 audio, and download directly to your device. No account is required for URL downloads; signing in is optional and saves your past download records.

## Implemented features
- React + Vite + TypeScript responsive UI.
- FastAPI backend with HTTPS-only, allowlisted URL validation (SSRF-safe).
- `POST /api/videos/metadata` — fetches public video details and available quality presets via `yt-dlp`.
- `GET /api/videos/download` and `POST /api/videos/download` — stream the selected H.264 MP4 or MP3 file and clean up temp storage afterwards. Both work anonymously; authenticated requests save a history record.
- `GET /api/videos/history`, `POST /api/videos/history`, `DELETE /api/videos/history/{id}` — user-scoped past download records (sign in required).
- Optional authenticated upload workflow: convert formats / extract audio with FFmpeg via Celery + Redis.
- JWT authentication and Argon2 password hashing; user-scoped job/history endpoints.
- SQLite development database; PostgreSQL configuration for deployment.
- Docker Compose for local development.
- Automated pytest suite covering URL validation, API basics, metadata, and download flows.

## Usage rights
Use this tool only for videos you own or are authorized to download, or for publicly available content permitted by the platform and applicable law. The application does not bypass DRM, paywalls, login requirements, or anti-bot protections.

## Requirements
- Python 3.11+
- Node.js 20+
- FFmpeg (`ffmpeg` and `ffprobe`) on PATH — required for MP3 audio extraction and media conversion
- Docker Desktop (optional, for PostgreSQL and Redis)

## Quick start — Windows PowerShell

### 1. Backend
```powershell
cd backend
py -3.11 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item ..\.env.example .env
uvicorn app.main:app --reload --port 8000
```
Swagger: http://localhost:8000/docs

For the optional upload-conversion worker, start Redis and run:
```powershell
celery -A app.workers.celery_app.celery_app worker --loglevel=INFO --pool=solo
```

### 2. Frontend
In a second terminal:
```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```
Open http://localhost:5173.

### 3. Docker services
From the project root:
```powershell
docker compose up --build
```
This starts PostgreSQL, Redis, API, worker, and frontend. Review `backend/.env` before production use.
Note: `frontend/Dockerfile` serves static assets; set `VITE_API_URL` at build time to reach the API container.

## Deployment
- **Vercel (default, no extra setup):** deploy the repository root. Root `vercel.json` builds `frontend/` and deploys Python serverless functions in `api/` that serve `/api/videos/metadata` and `/api/videos/download` with streamed responses for anonymous URL downloads. Accounts, saved history, and file conversion are disabled in this mode because there is no persistent database.
- **Full backend (accounts, history, uploads):** deploy `backend/` to a host that supports long-running requests, FFmpeg, Redis, and persistent storage (e.g. Render, Railway, Fly.io, or a VPS), then set `VITE_API_URL` in Vercel to that backend's public `/api` URL. When `VITE_API_URL` is set, the frontend uses that backend instead of the same-origin serverless functions.
- Set a strong random `SECRET_KEY`, restrict `CORS_ORIGINS` to your Vercel domain, and provision PostgreSQL + managed Redis.

See `docs/DEPLOYMENT.md` for more details.

## Tests
```powershell
cd backend
pytest -q
```
