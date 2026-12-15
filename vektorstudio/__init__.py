"""VektorStudio Flask application factory."""

from __future__ import annotations

import threading
import time

from flask import Flask, Response, g, jsonify, request
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.middleware.proxy_fix import ProxyFix

from vektorstudio.config import Config
from vektorstudio.engines import PotraceEngine, VTracerEngine
from vektorstudio.i18n import detect_lang, t
from vektorstudio.jobs import JobStore
from vektorstudio.routes import AppServices, create_blueprint
from vektorstudio.security import SQLiteRateLimiter, apply_security_headers

__version__ = "1.0.0"


def _start_cleanup_daemon(job_store: JobStore, interval_seconds: int = 60) -> None:
    def _loop() -> None:
        while True:
            time.sleep(interval_seconds)
            try:
                job_store.cleanup_expired()
            except Exception:
                pass

    thread = threading.Thread(target=_loop, name="vektorstudio-cleanup", daemon=True)
    thread.start()


def create_app(
    config: Config | None = None,
    *,
    start_cleanup_thread: bool = True,
) -> Flask:
    """Create and configure a VektorStudio Flask application instance."""
    cfg = config if config is not None else Config.from_env()

    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config["MAX_CONTENT_LENGTH"] = cfg.max_upload_bytes + 2 * 1024 * 1024
    app.config["VEKTORSTUDIO_CONFIG"] = cfg

    if cfg.trusted_proxies > 0:
        app.wsgi_app = ProxyFix(  # type: ignore[method-assign]
            app.wsgi_app,
            x_for=cfg.trusted_proxies,
            x_proto=cfg.trusted_proxies,
        )

    job_store = JobStore(
        cfg.job_root,
        ttl_seconds=cfg.job_ttl_seconds,
        max_jobs=cfg.max_jobs,
        max_job_root_bytes=cfg.max_job_root_bytes,
    )
    rate_limiter = SQLiteRateLimiter(cfg.job_root / ".ratelimit.sqlite3")
    potrace = PotraceEngine(
        cfg.potrace_bin,
        concurrency=cfg.concurrency,
        max_svg_bytes=cfg.max_svg_bytes,
        max_download_bytes=cfg.max_download_bytes,
    )
    vtracer = VTracerEngine(
        concurrency=cfg.concurrency,
        max_svg_bytes=cfg.max_svg_bytes,
    )
    vectorize_slots = threading.BoundedSemaphore(max(1, cfg.concurrency))
    pdf_slots = threading.BoundedSemaphore(max(1, cfg.concurrency // 2))

    app.extensions["vektorstudio"] = AppServices(
        config=cfg,
        job_store=job_store,
        rate_limiter=rate_limiter,
        potrace=potrace,
        vtracer=vtracer,
        vectorize_slots=vectorize_slots,
        pdf_slots=pdf_slots,
    )

    app.register_blueprint(create_blueprint())

    @app.errorhandler(RequestEntityTooLarge)
    def handle_too_large(_exc: RequestEntityTooLarge) -> Response:
        lang = detect_lang(request)
        max_mb = max(1, round(cfg.max_upload_bytes / (1024 * 1024)))
        resp = jsonify({"error": t("err.file_too_large", lang, max_mb=max_mb)})
        resp.status_code = 413
        return resp

    @app.after_request
    def attach_security_headers(response: Response) -> Response:
        is_svg_preview = bool(getattr(g, "is_svg_preview", False))
        return apply_security_headers(response, is_svg_preview=is_svg_preview)

    job_store.cleanup_expired()
    if start_cleanup_thread:
        _start_cleanup_daemon(job_store)

    return app


__all__ = ["Config", "__version__", "create_app"]
