# VektorStudio

**Privacy-first, self-hosted raster-to-vector workbench for print, plotter, laser/CNC, and design.**

Convert PNG, JPG, WebP, BMP, TIFF, and GIF artwork into crisp, production-ready vector graphics (**SVG, PDF, EPS, PS, DXF**) on your own machine or server — no cloud uploads, no accounts, no tracking, and automatic ephemeral file cleanup.

> **Live Demo:** [vektorstudio.tech-karl.dev](https://vektorstudio.tech-karl.dev) · **Bilingual UI:** English & German (`?lang=en` / `?lang=de`).

---

## Key Features

- **Dual Tracing Engines**
  - **Black & White (Potrace):** Precision monochrome tracing with exports to **SVG, PDF, EPS, PS, and DXF** — ideal for logos, vinyl plotters, laser cutters, stamps, and CAD workflows.
  - **Full Color (VTracer):** Multi-color stacked or cutout tracing to **SVG** for illustrations, emblems, and flat graphics.
- **Exact Physical Sizing & PDF Page Reference**
  - Export to exact physical dimensions in **mm, cm, in, or px (at custom DPI)** with `fit` (centered aspect-ratio preservation) or `stretch` modes.
  - Built-in page presets (**A4, A5, A6, US Letter, Sticker 50×50 mm, Badge 100×100 mm**), or upload any **reference PDF** (`pdfinfo`) to match its exact page size automatically.
- **Line-Weight Morphology & Pre-Processing**
  - Adjust stroke thickness (`-2` to `+5` morphological erosion/dilation), threshold, invert, speckle filtering (`turdsize`), corner smoothness, curve optimization, tight bounding-box crop (`--tight`), custom foreground color, and optional white background.
- **Interactive Split-Compare & Zoom Preview**
  - Inspect raster vs. vector side-by-side with live path counts, dimensions, and byte size before exporting.
- **Batch Processing & ZIP Export**
  - Vectorize multiple images in one session and download all results as a single sanitized **ZIP archive** with automatic duplicate-filename disambiguation.
- **Curated Workflow Presets**
  - One-click starting points: *Logo Sharp*, *Sketch / Drawing*, *Laser / Stamp*, *Technical / CAD*, *Color Logo*, and *Color Illustration*.
- **Production & Public Demo Hardening**
  - Multi-worker-safe SQLite (WAL) job registry with active download leases, SQLite sliding-window rate limiting, CSRF / `Origin` / `Sec-Fetch-Site` enforcement, strict `Content-Security-Policy` with **sandboxed SVG preview**, non-root Docker image, and `PUBLIC_DEMO_MODE=1`.

---

## Quickstart

### Option 1: Docker Compose (Recommended)

```bash
git clone https://github.com/TekarlDev/VektorStudio.git
cd VektorStudio
docker compose up -d
```

Open **http://localhost:8000** in your browser.

To expose a hardened public demo behind a reverse proxy (Caddy, Nginx, Traefik), uncomment `PUBLIC_DEMO_MODE: "1"` and `VEKTORSTUDIO_TRUSTED_PROXIES: "1"` in [`docker-compose.yml`](docker-compose.yml).

### Option 2: Local Development (`./run.sh`)

Requirements: Python 3.10+, `potrace` (or build tools to auto-build it via `./scripts/build-potrace.sh`), and optionally `poppler-utils` (`pdfinfo`) for PDF size references.

```bash
git clone https://github.com/TekarlDev/VektorStudio.git
cd VektorStudio
./run.sh
```

`./run.sh` creates `.venv`, installs dependencies from `requirements.txt`, locates or builds Potrace, and starts VektorStudio on `http://127.0.0.1:8000`. Stop it cleanly with `./stop.sh`.

---

## Configuration

All settings are controlled via environment variables (`vektorstudio/config.py`):

| Variable | Default (Self-Hosted) | Default (`PUBLIC_DEMO_MODE=1`) | Description |
| --- | --- | --- | --- |
| `HOST` | `127.0.0.1` (`0.0.0.0` in Docker) | `127.0.0.1` | Bind address for local/Waitress server |
| `PORT` | `8000` | `8000` | Listening port |
| `FLASK_DEBUG` | `0` | `0` | Enable Flask debug reloader (dev only) |
| `PUBLIC_DEMO_MODE` | `0` | `1` | Apply stricter public-facing limits and shorter TTLs |
| `POTRACE_BIN` | Auto-detected | Auto-detected | Explicit path to `potrace` binary (else `vendor/potrace/bin/potrace` or `PATH`) |
| `VEKTORSTUDIO_JOB_ROOT` | Per-user `0700` temp dir (`/var/lib/vektorstudio` in Docker) | Same | Private directory for ephemeral jobs and SQLite state |
| `VEKTORSTUDIO_CONCURRENCY` | `2` | `2` | Max concurrent vectorization jobs per worker (`1–16`) |
| `VEKTORSTUDIO_MAX_UPLOAD_MB` | `25` | `15` | Max upload size per image or reference PDF in MB (`1–200`) |
| `VEKTORSTUDIO_MAX_IMAGE_PIXELS` | `40000000` (40 MP) | `20000000` (20 MP) | Max decoded image pixel count (decompression-bomb protection) |
| `VEKTORSTUDIO_MAX_DIMENSION` | `5000` | `4000` | Max width/height in pixels before automatic downscaling |
| `VEKTORSTUDIO_MAX_JOB_ROOT_MB` | `1024` | `512` | Disk budget for temporary job storage before oldest inactive jobs are pruned |
| `VEKTORSTUDIO_MAX_BATCH_ITEMS` | `20` | `10` | Max jobs per batch ZIP download (`1–100`) |
| `VEKTORSTUDIO_MAX_BATCH_TOTAL_MB` | `100` | `50` | Max compressed batch ZIP size in MB (`5–1024`) |
| `VEKTORSTUDIO_JOB_TTL_SECONDS` | `1800` (30 min) | `900` (15 min) | Lifetime of temporary jobs before automatic cleanup (`60–86400`) |
| `VEKTORSTUDIO_MAX_JOBS` | `100` | `60` | Max retained jobs before oldest inactive jobs are pruned (`5–10000`) |
| `VEKTORSTUDIO_RATE_LIMIT_ENABLED` | `1` | `1` | Enable SQLite sliding-window rate limiter (`0` to disable) |
| `VEKTORSTUDIO_RATE_LIMIT_VECTORIZE_PER_MIN` | `120` | `30` | Max `/api/vectorize` requests per client IP per minute |
| `VEKTORSTUDIO_RATE_LIMIT_DOWNLOAD_PER_MIN` | `240` | `60` | Max `/api/jobs/<id>/download/<fmt>` requests per client IP per minute |
| `VEKTORSTUDIO_RATE_LIMIT_BATCH_PER_MIN` | `30` | `10` | Max `/api/batch/download` requests per client IP per minute |
| `VEKTORSTUDIO_RATE_LIMIT_PDF_PER_MIN` | `60` | `20` | Max `/api/pdf-size` requests per client IP per minute |
| `VEKTORSTUDIO_TRUSTED_PROXIES` | `0` | `0` | Number of trusted reverse proxies for `X-Forwarded-For` (`0–10`) |
| `VEKTORSTUDIO_REPO_URL` | `https://github.com/TekarlDev/VektorStudio` | Same | Repository link in footer |
| `VEKTORSTUDIO_SPONSOR_URL` | *(empty)* | *(empty)* | Optional sponsor/donation link in footer |
| `VEKTORSTUDIO_CONTACT_URL` | *(empty)* | *(empty)* | Optional contact/commercial link (`https://` or `mailto:`) |
| `VEKTORSTUDIO_AUTHOR_NAME` | *(empty)* | *(empty)* | Optional author/operator display name |
| `VEKTORSTUDIO_AUTHOR_URL` | *(empty)* | *(empty)* | Optional author/operator website URL |

---

## Architecture & Multi-Worker Design

```text
Browser ──► Reverse Proxy (optional) ──► Gunicorn (N workers × M threads)
                                              │
          ┌───────────────────────────────────┴───────────────────────────────────┐
          ▼                                   ▼                                   ▼
   vektorstudio/routes.py            vektorstudio/jobs.py                vektorstudio/security.py
   - Request parsing & validation    - SQLite WAL job registry           - Origin / Sec-Fetch-Site CSRF
   - Bounded concurrency semaphore   - Lease-based active_count locks    - SQLite WAL sliding-window RL
   - Streaming downloads & ZIP       - Private 0700 per-job dirs         - Sandboxed SVG preview CSP
          │
          ├──► vektorstudio/engines/potrace.py        (B&W: SVG, PDF, EPS, PS, DXF)
          ├──► vektorstudio/engines/vtracer_engine.py (Color: SVG)
          └──► vektorstudio/pdf_ref.py                (PDF page-size inspection via pdfinfo)
```

- **Multi-Worker Safe:** Both `JobStore` (`.jobs.sqlite3`) and `SQLiteRateLimiter` (`.ratelimit.sqlite3`) use SQLite in **WAL mode** with `BEGIN IMMEDIATE` transactions, so multiple Gunicorn workers safely share state without race conditions.
- **Lease-Protected Streaming:** Active previews, downloads, and batch ZIP exports acquire a short lease (`active_count` + `lease_until`). Background TTL cleanup and overflow pruning never delete a job while it is actively streaming.
- **Defense-in-Depth:** Every response carries hardened security headers; SVG previews are served with `Content-Security-Policy: sandbox; default-src 'none'; style-src 'unsafe-inline'` so traced SVG output cannot execute scripts in the browser.

---

## Roadmap

- **v1.1 — Centerline Tracing:** Single-stroke centerline vectorization for pen plotters, engraving, and CNC routing.
- **v1.2 — REST API & CLI:** Token-authenticated headless REST API and command-line batch tool for automated print/design pipelines.

---

## Contributing

Contributions, bug reports, and translations are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

---

## Security

Please report security vulnerabilities responsibly as described in [SECURITY.md](SECURITY.md).

---

## License

VektorStudio is free and open-source software licensed under the **GNU Affero General Public License v3.0 (AGPL-3.0-or-later)**. See [LICENSE](LICENSE) for full terms.

### Third-Party Components

- **Potrace** — Copyright © Peter Selinger, licensed under the **GNU General Public License v2.0 (GPL-2.0-or-later)**. Invoked as an external CLI subprocess.
- **VTracer** — Copyright © VisionCortex, licensed under the **MIT License**.

---

## Commercial Licensing & Support

Using VektorStudio inside a proprietary SaaS product, print shop portal, or internal enterprise pipeline where AGPL-3.0 terms do not fit?

**Commercial license, higher limits, or custom workflow? [Get in touch at tech-karl.dev](https://tech-karl.dev).** You can also customize `VEKTORSTUDIO_CONTACT_URL` on self-hosted deployments.
