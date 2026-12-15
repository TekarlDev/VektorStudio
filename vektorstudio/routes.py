"""HTTP routes and request parsing for VektorStudio."""

from __future__ import annotations

import math
import re
import shutil
import tempfile
import threading
import time
import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from flask import (
    Blueprint,
    Flask,
    Response,
    abort,
    current_app,
    g,
    jsonify,
    render_template,
    request,
    send_file,
)
from werkzeug.datastructures import MultiDict
from werkzeug.wsgi import ClosingIterator

from vektorstudio.config import Config
from vektorstudio.engines import (
    FORMATS,
    ImageValidationError,
    PotraceEngine,
    PotraceError,
    VTracerEngine,
    VTracerError,
    prepare_bw_bitmap,
    prepare_color_image,
)
from vektorstudio.i18n import SUPPORTED_LANGS, detect_lang, normalize_lang, t
from vektorstudio.jobs import JobRecord, JobStore, allowed_formats_for_mode
from vektorstudio.pdf_ref import PdfReferenceError, inspect_pdf_size, is_pdfinfo_available
from vektorstudio.presets import PAGE_SIZES, PRESETS
from vektorstudio.security import (
    SQLiteRateLimiter,
    get_client_ip,
    safe_stem,
    same_origin_request,
    validate_job_id,
)

HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


@dataclass
class AppServices:
    """Shared backend services attached to the Flask application."""

    config: Config
    job_store: JobStore
    rate_limiter: SQLiteRateLimiter
    potrace: PotraceEngine
    vtracer: VTracerEngine
    vectorize_slots: threading.BoundedSemaphore
    pdf_slots: threading.BoundedSemaphore = field(
        default_factory=lambda: threading.BoundedSemaphore(1)
    )
    cleanup_lock: threading.Lock = field(default_factory=threading.Lock)
    last_cleanup: float = 0.0


def _get_services() -> AppServices:
    return current_app.extensions["vektorstudio"]


def _once(fn: Callable[[], None]) -> Callable[[], None]:
    called = False
    lock = threading.Lock()

    def _wrapper() -> None:
        nonlocal called
        with lock:
            if called:
                return
            called = True
        fn()

    return _wrapper


def _error(message: str, status: int = 400, *, headers: dict[str, str] | None = None) -> tuple[Response, int] | Response:
    resp = jsonify({"error": message})
    resp.status_code = status
    if headers:
        for key, value in headers.items():
            resp.headers[key] = value
    return resp


def _error_key(
    key: str,
    status: int = 400,
    *,
    headers: dict[str, str] | None = None,
    **kwargs: Any,
) -> Response:
    lang = detect_lang(request)
    return _error(t(key, lang, **kwargs), status, headers=headers)  # type: ignore[return-value]


def _check_rate_limit(bucket: str, limit_per_min: int) -> Response | None:
    services = _get_services()
    if not services.config.rate_limit_enabled:
        return None

    client_ip = get_client_ip(request, services.config.trusted_proxies)
    allowed, retry_after = services.rate_limiter.check(
        bucket=bucket,
        client_key=client_ip,
        limit=limit_per_min,
        window_seconds=60,
    )
    if not allowed:
        return _error_key(
            "err.rate_limited",
            429,
            headers={"Retry-After": str(retry_after)},
            seconds=retry_after,
        )
    return None


def _check_csrf_and_rate_limit(bucket: str, limit_per_min: int) -> Response | None:
    if not same_origin_request(request):
        return _error_key("err.invalid_origin", 403)
    return _check_rate_limit(bucket, limit_per_min)


def _maybe_cleanup_expired(services: AppServices, min_interval: float = 30.0) -> None:
    now = time.monotonic()
    with services.cleanup_lock:
        if now - services.last_cleanup < min_interval:
            return
        services.last_cleanup = now
    services.job_store.cleanup_expired()


def _fmt_number(value: Any, default: float, low: float, high: float) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        parsed = default
    if not math.isfinite(parsed):
        parsed = default
    return max(low, min(high, parsed))


def _fmt_int(value: Any, default: int, low: int, high: int) -> int:
    return int(round(_fmt_number(value, float(default), float(low), float(high))))


def _fmt_bool(value: Any) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "on", "yes"}


def _parse_target_settings(form: MultiDict[str, str]) -> dict[str, Any]:
    unit = form.get("target_unit", "mm")
    if unit not in {"mm", "cm", "in", "px"}:
        unit = "mm"

    unit_factor = {"mm": 1.0, "cm": 10.0, "in": 25.4}.get(unit)
    dpi = _fmt_int(form.get("target_dpi", 96), 96, 36, 1200)

    if unit == "px" or unit_factor is None:
        default_width = 150.0 / 25.4 * dpi
        default_height = 100.0 / 25.4 * dpi
    else:
        default_width = 150.0 / unit_factor
        default_height = 100.0 / unit_factor

    width = _fmt_number(form.get("target_width", default_width), default_width, 0.1, 100000.0)
    height = _fmt_number(form.get("target_height", default_height), default_height, 0.1, 100000.0)

    if unit == "px" or unit_factor is None:
        width_mm = width / dpi * 25.4
        height_mm = height / dpi * 25.4
    else:
        width_mm = width * unit_factor
        height_mm = height * unit_factor

    width_mm = max(1.0, min(2000.0, width_mm))
    height_mm = max(1.0, min(2000.0, height_mm))

    return {
        "white_background": _fmt_bool(form.get("white_background")),
        "target_enabled": _fmt_bool(form.get("target_enabled")),
        "target_width_mm": width_mm,
        "target_height_mm": height_mm,
        "target_unit": unit,
        "target_dpi": dpi,
        "target_mode": "stretch" if form.get("target_mode") == "stretch" else "fit",
    }


def _parse_bw_settings(form: MultiDict[str, str]) -> dict[str, Any]:
    color = (form.get("color") or "#000000").strip()
    if not HEX_COLOR_RE.fullmatch(color):
        color = "#000000"

    settings = _parse_target_settings(form)
    settings.update(
        {
            "threshold": _fmt_int(form.get("threshold", 50), 50, 1, 99),
            "turdsize": _fmt_int(form.get("turdsize", 2), 2, 0, 50),
            "line_weight": _fmt_int(form.get("line_weight", 0), 0, -2, 5),
            "alphamax": round(_fmt_number(form.get("alphamax", 1.0), 1.0, 0.0, 1.334), 3),
            "opttolerance": round(_fmt_number(form.get("opttolerance", 0.2), 0.2, 0.0, 1.0), 3),
            "invert": _fmt_bool(form.get("invert")),
            "crop": _fmt_bool(form.get("crop")),
            "color": color.lower(),
        }
    )
    return settings


def _parse_color_settings(form: MultiDict[str, str]) -> dict[str, Any]:
    colormode = form.get("colormode", "color")
    if colormode not in {"color", "binary"}:
        colormode = "color"

    hierarchical = form.get("hierarchical", "stacked")
    if hierarchical not in {"stacked", "cutout"}:
        hierarchical = "stacked"

    trace_mode = form.get("trace_mode", "spline")
    if trace_mode not in {"spline", "polygon", "none"}:
        trace_mode = "spline"

    settings = _parse_target_settings(form)
    settings.update(
        {
            "colormode": colormode,
            "hierarchical": hierarchical,
            "trace_mode": trace_mode,
            "filter_speckle": _fmt_int(form.get("filter_speckle", 4), 4, 0, 128),
            "color_precision": _fmt_int(form.get("color_precision", 6), 6, 1, 8),
            "layer_difference": _fmt_int(form.get("layer_difference", 16), 16, 0, 255),
            "corner_threshold": _fmt_int(form.get("corner_threshold", 60), 60, 0, 180),
            "length_threshold": round(
                _fmt_number(form.get("length_threshold", 4.0), 4.0, 3.5, 10.0), 2
            ),
            "splice_threshold": _fmt_int(form.get("splice_threshold", 45), 45, 0, 180),
            "path_precision": _fmt_int(form.get("path_precision", 3), 3, 1, 8),
        }
    )
    return settings


def _build_target_payload(settings: dict[str, Any]) -> dict[str, Any]:
    if not settings.get("target_enabled"):
        return {}

    unit = settings["target_unit"]
    if unit == "px":
        dpi = int(settings["target_dpi"])
        return {
            "target_width": round(float(settings["target_width_mm"]) / 25.4 * dpi, 1),
            "target_height": round(float(settings["target_height_mm"]) / 25.4 * dpi, 1),
            "target_unit": "px",
            "target_dpi": dpi,
            "target_mode": settings["target_mode"],
        }

    unit_factor = {"mm": 1.0, "cm": 10.0, "in": 25.4}[unit]
    return {
        "target_width": round(float(settings["target_width_mm"]) / unit_factor, 2),
        "target_height": round(float(settings["target_height_mm"]) / unit_factor, 2),
        "target_unit": unit,
        "target_mode": settings["target_mode"],
    }


def create_blueprint() -> Blueprint:
    bp = Blueprint("vektorstudio", __name__)

    @bp.get("/")
    def index() -> Response:
        services = _get_services()
        cfg = services.config
        lang = detect_lang(request)
        potrace_ok = services.potrace.available
        vtracer_ok = services.vtracer.available
        pdfinfo_ok = is_pdfinfo_available()

        client_config = {
            "max_upload_bytes": cfg.max_upload_bytes,
            "max_upload_mb": round(cfg.max_upload_bytes / (1024 * 1024)),
            "max_batch_items": cfg.max_batch_items,
            "max_batch_total_bytes": cfg.max_batch_total_bytes,
            "job_ttl_seconds": cfg.job_ttl_seconds,
            "public_demo_mode": cfg.public_demo_mode,
            "potrace_available": potrace_ok,
            "vtracer_available": vtracer_ok,
            "pdfinfo_available": pdfinfo_ok,
            "lang": lang,
            "supported_langs": list(SUPPORTED_LANGS),
        }

        html = render_template(
            "index.html",
            potrace_available=potrace_ok,
            vtracer_available=vtracer_ok,
            pdfinfo_available=pdfinfo_ok,
            public_demo_mode=cfg.public_demo_mode,
            lang=lang,
            client_config=client_config,
            presets=PRESETS,
            page_sizes=PAGE_SIZES,
            footer_links=cfg.footer_links,
        )
        response = Response(html, mimetype="text/html; charset=utf-8")
        explicit_lang = normalize_lang(request.args.get("lang"))
        if explicit_lang:
            response.set_cookie(
                "vs_lang",
                explicit_lang,
                max_age=365 * 24 * 3600,
                samesite="Lax",
                secure=request.is_secure,
                httponly=False,
            )
        return response

    @bp.get("/healthz")
    def healthz() -> Response:
        from vektorstudio import __version__

        services = _get_services()
        return jsonify(
            {
                "ok": True,
                "potrace": services.potrace.available,
                "vtracer": services.vtracer.available,
                "pdfinfo": is_pdfinfo_available(),
                "public_demo_mode": services.config.public_demo_mode,
                "version": __version__,
            }
        )

    @bp.get("/api/presets")
    def api_presets() -> Response:
        return jsonify({"presets": PRESETS, "page_sizes": PAGE_SIZES})

    @bp.post("/api/pdf-size")
    def pdf_size() -> Response:
        services = _get_services()
        blocked = _check_csrf_and_rate_limit("pdf", services.config.rate_limit_pdf_per_min)
        if blocked is not None:
            return blocked

        if not services.pdf_slots.acquire(blocking=False):
            return _error_key("err.server_busy", 429)

        try:
            upload = request.files.get("file")
            if upload is None or not upload.filename:
                return _error_key("err.no_pdf", 400)

            max_pdf = services.config.pdf_ref_max_bytes
            data = upload.read(max_pdf + 1)
            try:
                page_size = inspect_pdf_size(
                    data,
                    max_bytes=max_pdf,
                    tmp_dir=services.job_store.tmp_dir,
                )
            except PdfReferenceError as exc:
                return _error_key(exc.message_key, exc.status, **exc.params)

            return jsonify(page_size.to_dict())
        finally:
            services.pdf_slots.release()

    @bp.post("/api/vectorize")
    def vectorize() -> Response:
        services = _get_services()
        blocked = _check_csrf_and_rate_limit(
            "vectorize",
            services.config.rate_limit_vectorize_per_min,
        )
        if blocked is not None:
            return blocked

        _maybe_cleanup_expired(services)

        if not services.vectorize_slots.acquire(blocking=False):
            return _error_key("err.server_busy", 429)

        try:
            return _vectorize_impl(services)
        finally:
            services.vectorize_slots.release()

    def _vectorize_impl(services: AppServices) -> Response:
        cfg = services.config
        mode = (request.form.get("mode") or "bw").strip().lower()
        if mode not in {"bw", "color"}:
            return _error_key("err.invalid_mode", 400)

        if mode == "bw" and not services.potrace.available:
            return _error_key("err.potrace_missing", 500)
        if mode == "color" and not services.vtracer.available:
            return _error_key("err.vtracer_missing", 501)

        upload = request.files.get("file")
        if upload is None or not upload.filename:
            return _error_key("err.no_file", 400)

        data = upload.read(cfg.max_upload_bytes + 1)
        if not data:
            return _error_key("err.empty_file", 400)
        if len(data) > cfg.max_upload_bytes:
            max_mb = max(1, round(cfg.max_upload_bytes / (1024 * 1024)))
            return _error_key("err.file_too_large", 413, max_mb=max_mb)

        job_id, job_dir = services.job_store.allocate_job_dir()
        try:
            if mode == "bw":
                settings = _parse_bw_settings(request.form)
                prep = prepare_bw_bitmap(
                    data,
                    settings,
                    job_dir / "input.pbm",
                    max_image_pixels=cfg.max_image_pixels,
                    max_dimension=cfg.max_dimension,
                )
                content_w: float = float(prep.content_width)
                content_h: float = float(prep.content_height)

                if settings["target_enabled"] and settings["crop"] and settings["target_mode"] == "fit":
                    tight_size = services.potrace.measure_tight_size(
                        job_dir,
                        settings,
                        content_width=prep.content_width,
                    )
                    if tight_size is not None:
                        content_w, content_h = tight_size

                svg_path = services.potrace.convert(
                    job_dir,
                    settings,
                    "svg",
                    input_width=prep.width,
                    input_height=prep.height,
                    content_width=content_w,
                    content_height=content_h,
                )
                output_width, output_height, path_count, svg_bytes = services.potrace.postprocess_svg(
                    svg_path,
                    settings,
                    input_width=prep.width,
                    input_height=prep.height,
                )
                cropped = bool(
                    settings["crop"]
                    and content_w > 0
                    and content_h > 0
                    and (abs(content_w - prep.width) > 0.5 or abs(content_h - prep.height) > 0.5)
                )
            else:
                settings = _parse_color_settings(request.form)
                prep = prepare_color_image(
                    data,
                    job_dir / "input.png",
                    max_image_pixels=cfg.max_image_pixels,
                    max_dimension=cfg.max_dimension,
                )
                content_w = float(prep.width)
                content_h = float(prep.height)
                output_width, output_height, path_count, svg_bytes = services.vtracer.vectorize(
                    job_dir / "input.png",
                    job_dir / "output.svg",
                    settings,
                    input_width=prep.width,
                    input_height=prep.height,
                )
                cropped = False

            safe_upload_name = (upload.filename or "vektor")[:255]
            record = JobRecord(
                id=job_id,
                mode=mode,
                dir=job_dir,
                created=time.time(),
                name=safe_upload_name,
                settings=settings,
                width=output_width,
                height=output_height,
                input_width=prep.width,
                input_height=prep.height,
                content_width=content_w,
                content_height=content_h,
                resized=prep.resized,
                paths=path_count,
                svg_bytes=svg_bytes,
            )
            services.job_store.create_job(record)
            services.job_store.prune_overflow()

            return jsonify(
                {
                    "id": record.id,
                    "mode": record.mode,
                    "formats": record.formats,
                    "width": record.width,
                    "height": record.height,
                    "input_width": record.input_width,
                    "input_height": record.input_height,
                    "resized": record.resized,
                    "cropped": cropped,
                    "paths": record.paths,
                    "svg_bytes": record.svg_bytes,
                    "preview_url": f"/api/jobs/{record.id}/preview.svg",
                    "name": record.name,
                    **_build_target_payload(settings),
                }
            )
        except ImageValidationError as exc:
            shutil.rmtree(job_dir, ignore_errors=True)
            return _error_key(exc.message_key, 400, **exc.params)
        except ValueError as exc:
            shutil.rmtree(job_dir, ignore_errors=True)
            key = str(exc)
            if key.startswith("err."):
                return _error_key(key, 400)
            return _error_key("err.vectorize_unexpected", 400)
        except (PotraceError, VTracerError) as exc:
            shutil.rmtree(job_dir, ignore_errors=True)
            if exc.detail:
                current_app.logger.warning("Engine error (%s): %s", exc.message_key, exc.detail)
            return _error_key(exc.message_key, exc.status)
        except Exception:
            shutil.rmtree(job_dir, ignore_errors=True)
            current_app.logger.exception("Vectorization failed")
            return _error_key("err.vectorize_unexpected", 500)

    @bp.get("/api/jobs/<job_id>/preview.svg")
    def preview(job_id: str) -> Response:
        if not validate_job_id(job_id):
            abort(404)

        services = _get_services()
        blocked = _check_rate_limit("download", services.config.rate_limit_download_per_min)
        if blocked is not None:
            return blocked

        job = services.job_store.acquire_job(job_id)
        if job is None:
            abort(404)

        release = _once(lambda: services.job_store.release_job(job_id))
        path = job.dir / "output.svg"
        if not path.is_file():
            release()
            abort(404)

        g.is_svg_preview = True
        try:
            response = send_file(path, mimetype="image/svg+xml", max_age=0)
        except Exception:
            release()
            raise

        response.headers["Cache-Control"] = "no-store"
        response.response = ClosingIterator(response.response, release)
        response.call_on_close(release)
        return response

    @bp.get("/api/jobs/<job_id>/download/<fmt>")
    def download(job_id: str, fmt: str) -> Response:
        if not validate_job_id(job_id) or fmt not in FORMATS:
            abort(404)

        services = _get_services()
        blocked = _check_rate_limit("download", services.config.rate_limit_download_per_min)
        if blocked is not None:
            return blocked

        job = services.job_store.acquire_job(job_id)
        if job is None:
            abort(404)

        release = _once(lambda: services.job_store.release_job(job_id))

        if fmt not in allowed_formats_for_mode(job.mode):
            release()
            return _error_key("err.format_unsupported_for_mode", 400, fmt=fmt, mode=job.mode)

        try:
            if job.mode == "bw":
                path = services.potrace.convert(
                    job.dir,
                    job.settings,
                    fmt,
                    input_width=job.input_width,
                    input_height=job.input_height,
                    content_width=job.content_width,
                    content_height=job.content_height,
                    acquire_timeout=5.0,
                )
                if fmt != "svg":
                    services.job_store.prune_overflow()
            else:
                path = job.dir / "output.svg"
                if not path.is_file():
                    release()
                    abort(404)
        except PotraceError as exc:
            release()
            if exc.detail:
                current_app.logger.warning("Potrace download error (%s): %s", exc.message_key, exc.detail)
            return _error_key(exc.message_key, exc.status)
        except Exception:
            release()
            raise

        if path.stat().st_size > services.config.max_download_bytes:
            if fmt != "svg":
                path.unlink(missing_ok=True)
            release()
            return _error_key("err.download_too_large", 413)

        if fmt == "svg":
            g.is_svg_preview = True

        try:
            stem = safe_stem(job.name)
            response = send_file(
                path,
                mimetype=FORMATS[fmt][0],
                as_attachment=True,
                download_name=f"{stem}.{FORMATS[fmt][1]}",
                max_age=0,
            )
        except Exception:
            release()
            raise

        response.headers["Cache-Control"] = "no-store"
        response.response = ClosingIterator(response.response, release)
        response.call_on_close(release)
        return response

    @bp.post("/api/batch/download")
    def batch_download() -> Response:
        services = _get_services()
        blocked = _check_csrf_and_rate_limit("batch", services.config.rate_limit_batch_per_min)
        if blocked is not None:
            return blocked

        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return _error_key("err.invalid_json", 400)

        ids = payload.get("ids")
        fmt = payload.get("format")
        if not isinstance(fmt, str) or fmt not in FORMATS:
            return _error_key("err.invalid_format", 400)

        max_items = services.config.max_batch_items
        if (
            not isinstance(ids, list)
            or not 1 <= len(ids) <= max_items
            or not all(isinstance(job_id, str) and validate_job_id(job_id) for job_id in ids)
            or len(set(ids)) != len(ids)
        ):
            return _error_key("err.invalid_batch_ids", 400, max_items=max_items)

        jobs, problem = services.job_store.acquire_many(ids)
        if jobs is None:
            return _error_key("err.jobs_missing_or_expired", 404, ids=", ".join(problem))

        tmp_path: Path | None = None
        try:
            if not all(fmt in allowed_formats_for_mode(job.mode) for job in jobs):
                return _error_key("err.batch_format_mismatch", 400, fmt=fmt)

            services.job_store.tmp_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                prefix="vektorstudio-batch-",
                suffix=".zip",
                dir=str(services.job_store.tmp_dir),
                delete=False,
            ) as handle:
                tmp_path = Path(handle.name)

            used_names: set[str] = set()
            total_bytes = 0
            cfg = services.config
            deadline = time.monotonic() + 90.0

            with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                for job in jobs:
                    if time.monotonic() > deadline:
                        return _error_key("err.batch_timeout", 504)

                    if job.mode == "bw":
                        try:
                            path = services.potrace.convert(
                                job.dir,
                                job.settings,
                                fmt,
                                input_width=job.input_width,
                                input_height=job.input_height,
                                content_width=job.content_width,
                                content_height=job.content_height,
                                acquire_timeout=5.0,
                            )
                        except PotraceError as exc:
                            if exc.detail:
                                current_app.logger.warning(
                                    "Potrace batch error (%s): %s", exc.message_key, exc.detail
                                )
                            return _error_key(exc.message_key, exc.status)
                    else:
                        path = job.dir / "output.svg"
                        if not path.is_file():
                            return _error_key("err.jobs_missing_or_expired", 404, ids=job.id)

                    size = path.stat().st_size
                    if size > cfg.max_download_bytes:
                        if fmt != "svg":
                            path.unlink(missing_ok=True)
                        return _error_key("err.download_too_large", 413)
                    if total_bytes + size > cfg.max_batch_uncompressed_bytes:
                        return _error_key("err.zip_too_large", 413)
                    total_bytes += size

                    stem = safe_stem(job.name)
                    ext = FORMATS[fmt][1]
                    filename = f"{stem}.{ext}"
                    suffix = 2
                    while filename.casefold() in used_names:
                        filename = f"{stem}-{suffix}.{ext}"
                        suffix += 1
                    used_names.add(filename.casefold())
                    archive.write(path, arcname=filename)

                    if tmp_path.stat().st_size > cfg.max_batch_total_bytes:
                        return _error_key("err.zip_too_large", 413)

            if tmp_path.stat().st_size > cfg.max_batch_total_bytes:
                return _error_key("err.zip_too_large", 413)

            archive_path = tmp_path
            response = send_file(
                archive_path,
                mimetype="application/zip",
                as_attachment=True,
                download_name="vektorstudio.zip",
                max_age=0,
            )
            response.headers["Cache-Control"] = "no-store"
            cleanup = _once(lambda: archive_path.unlink(missing_ok=True))
            response.response = ClosingIterator(response.response, cleanup)
            response.call_on_close(cleanup)
            tmp_path = None
            return response
        except Exception:
            current_app.logger.exception("Batch download failed")
            return _error_key("err.batch_unexpected", 500)
        finally:
            for job in jobs:
                services.job_store.release_job(job.id)
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)
            services.job_store.prune_overflow()

    @bp.delete("/api/jobs/<job_id>")
    def delete_job(job_id: str) -> tuple[str, int] | Response:
        services = _get_services()
        blocked = _check_csrf_and_rate_limit("delete", services.config.rate_limit_delete_per_min)
        if blocked is not None:
            return blocked
        if not validate_job_id(job_id):
            abort(404)

        if not services.job_store.delete_job(job_id):
            abort(404)
        return "", 204

    return bp
