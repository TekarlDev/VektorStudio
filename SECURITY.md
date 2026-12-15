# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| 1.0.x | Yes |

## Security Architecture & Threat Model

VektorStudio processes untrusted user-supplied images and PDFs. Its default configuration enforces defense-in-depth across the stack:

- **Input Validation & Resource Bounds:** Uploads are checked for empty/oversized payloads (`MAX_CONTENT_LENGTH` and `VEKTORSTUDIO_MAX_UPLOAD_MB`), pixel-count limits (`40 MP` against decompression bombs), maximum image dimensions (`5000 px`), SVG output size limits, and bounded concurrency semaphores.
- **Subprocess Isolation:** `potrace` and `pdfinfo` are invoked via `subprocess.run` with explicit argument lists (never `shell=True`), `--` argument terminators, and hard execution timeouts.
- **Path & Job Containment:** Job IDs are strictly validated as 32-character lowercase hex UUIDs (`^[0-9a-f]{32}$`), stored in private `0700` directories, and verified against `job_root` containment. Download filenames are sanitized via `safe_stem()`.
- **Sandboxed SVG Previews:** `/api/jobs/<id>/preview.svg` is served with `Content-Security-Policy: sandbox; default-src 'none'; style-src 'unsafe-inline'` alongside `X-Content-Type-Options: nosniff` and `X-Frame-Options: DENY`.
- **CSRF & Abuse Protection:** State-changing endpoints (`POST` / `DELETE`) verify `Origin` and `Sec-Fetch-Site` headers and enforce a multi-worker-safe SQLite sliding-window rate limiter (`429 Too Many Requests` with `Retry-After`).
- **Reverse Proxy Safety:** `X-Forwarded-For` is ignored unless `VEKTORSTUDIO_TRUSTED_PROXIES` is explicitly configured to match the number of trusted proxies in front of the app.
- **Container Hardening:** The official `Dockerfile` runs as a dedicated non-root user (`vektorstudio`, UID `10001`), installs no compilers in the final stage, and supports `read_only: true` + `tmpfs` deployments.

### Out of Scope / Operator Responsibilities

- TLS termination should be handled by a reverse proxy (Caddy, Nginx, Traefik) in front of VektorStudio.
- When deploying publicly, set `PUBLIC_DEMO_MODE=1`, configure `VEKTORSTUDIO_TRUSTED_PROXIES`, and apply container CPU/memory/PID limits as documented in `docker-compose.yml`.

## Reporting a Vulnerability

**Please do not report security vulnerabilities through public GitHub issues.**

Instead, please use one of the following private channels:

1. **GitHub Security Advisories** (preferred): open a private vulnerability report via the repository's **Security → Advisories → Report a vulnerability** page.
2. **Direct contact:** reach out via the security contact listed in the repository profile or deployment footer.

Please include:
- A clear description of the vulnerability and potential impact.
- Steps to reproduce or a minimal proof-of-concept (e.g. crafted file or HTTP request).
- Affected version and deployment configuration (Docker, reverse proxy, etc.).

### Response Targets

- **Acknowledgement:** within 3 business days.
- **Triage & fix plan:** within 7 business days for confirmed issues.
- **Coordinated disclosure:** we will work with you on a fix and credit you in the release notes unless you prefer to remain anonymous.
