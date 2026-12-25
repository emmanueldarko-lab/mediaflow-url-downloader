# Security notes and operational checklist

- HTTPS-only URL parsing with exact hostname allowlist; no URL fetching or redirects are performed by the URL validation endpoint.
- Do not add arbitrary server-side fetches. If a future approved API call accepts URLs, implement strict egress controls, DNS/IP validation, redirect revalidation, and timeouts.
- Passwords use Argon2. Access JWTs are short-lived; token revocation/refresh rotation is not yet implemented.
- User job queries and file delivery are scoped to the authenticated owner.
- Uploaded files are stored with server-generated UUID names and size-limited. FFmpeg runs in the worker, not in the API request.
- Run workers in isolated containers with CPU, memory, disk, process, and time limits. Treat all uploaded files as hostile.
- Configure exact CORS origins, TLS, secret management, rate limits, monitoring, backups, and private object storage before production.
- Never grant admin role through public registration. Bootstrap the first admin through a protected operational command/migration.
- No platform stream extraction, scraping, DRM bypass, or access-control circumvention is implemented.
