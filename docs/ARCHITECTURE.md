# Architecture

The browser application communicates with FastAPI. FastAPI owns authentication, validation, persistence, authorization checks, and job creation. PostgreSQL is the production relational database; SQLite is provided only as a convenient local-development default. Redis brokers Celery tasks. A separate worker executes FFmpeg against uploaded, user-authorized files. Output is kept in private local development storage in this starter.

## Platform links versus media files
The URL engine performs local syntax/domain/path validation only. It does not fetch the URL, so it cannot retrieve metadata without a platform-specific authorized API integration. YouTube and Facebook adapters explicitly report that credentials/permissions are not configured. A recognized link does not imply that a download is available or authorized.

## Production evolution
Replace local output storage with a private S3-compatible storage adapter, use short-lived signed URLs, add Alembic migrations, refresh-token rotation/revocation, rate limiting, audit events, cleanup/retention scheduling, job cancellation/revocation semantics, and deployment-specific health checks. Run FFmpeg only in isolated workers with resource limits.
