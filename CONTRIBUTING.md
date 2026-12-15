# Contributing to VektorStudio

Thank you for your interest in contributing to VektorStudio! We welcome bug reports, feature improvements, security fixes, documentation updates, and translations.

## Development Setup

1. **Fork & clone** the repository:
   ```bash
   git clone https://github.com/TekarlDev/VektorStudio.git
   cd VektorStudio
   ```

2. **Create a virtual environment & install dependencies** (including `pytest`):
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install --upgrade pip
   pip install -r requirements.txt
   pip install -e ".[dev]"
   ```

3. **Ensure system binaries are available**:
   - **Potrace** (required for B&W mode): install via your package manager (`apt install potrace` / `brew install potrace`) or run `./scripts/build-potrace.sh`.
   - **Poppler (`pdfinfo`)** (optional, for PDF page-size references): `apt install poppler-utils` / `brew install poppler`.

4. **Run the development server**:
   ```bash
   FLASK_DEBUG=1 .venv/bin/python wsgi.py
   ```

## Running Tests

Run the full test suite with `pytest`:

```bash
pytest
```

For verbose output or a specific file:

```bash
pytest -v tests/test_backend.py
pytest -v tests/test_security.py
```

If `vtracer` is not installed locally, color-engine unit tests run with a mock while real-engine tests skip cleanly.

## Code Style & Guidelines

- **Python 3.10+** with full type annotations (`from __future__ import annotations`).
- Keep backend modules cleanly separated:
  - `vektorstudio/config.py` — immutable configuration & env parsing
  - `vektorstudio/security.py` — CSRF/Origin, IP handling, rate limiting, CSP, filename sanitization
  - `vektorstudio/jobs.py` — multi-worker SQLite job store & leases
  - `vektorstudio/engines/` — tracing engines & image/SVG helpers
  - `vektorstudio/routes.py` — HTTP endpoints & request validation
  - `vektorstudio/i18n.py` — EN/DE strings (add both languages for any new user-facing error or preset)
- **No external runtime CDN dependencies** in templates/static assets — VektorStudio is privacy-first and must work completely offline.
- **Security first:** never weaken CSP, Origin checks, job ID validation, or path containment.

## Pull Request Checklist

- [ ] Changes are focused and well-scoped.
- [ ] New or changed behavior is covered by tests in `tests/`.
- [ ] `pytest` passes without warnings or failures.
- [ ] Any new environment variables are documented in `README.md` and `docker-compose.yml`.
- [ ] Any new user-facing strings include both English (`en`) and German (`de`) entries in `vektorstudio/i18n.py`.
- [ ] Contributions are submitted under VektorStudio's **AGPL-3.0-or-later** license.
