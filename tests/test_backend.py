"""Comprehensive backend unit and integration tests for VektorStudio."""

from __future__ import annotations

import io
import re
import time
import zipfile
from pathlib import Path

import pytest
from PIL import Image

from vektorstudio.engines.preprocessing import ImageValidationError, prepare_bw_bitmap
from vektorstudio.engines.vtracer_engine import is_vtracer_available
from vektorstudio.i18n import detect_lang, t
from vektorstudio.jobs import JobRecord, JobStore
from vektorstudio.pdf_ref import is_pdfinfo_available
from vektorstudio.presets import PAGE_SIZES, PRESETS


def _upload_file(data: bytes, filename: str = "logo.png"):
    return (io.BytesIO(data), filename)


# ---------------------------------------------------------------------------
# Basic endpoints: /healthz, /api/presets, GET /
# ---------------------------------------------------------------------------


def test_healthz(client):
    resp = client.get("/healthz")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["ok"] is True
    assert body["version"] == "1.0.0"
    assert isinstance(body["potrace"], bool)
    assert isinstance(body["vtracer"], bool)
    assert isinstance(body["pdfinfo"], bool)
    assert body["public_demo_mode"] is False


def test_presets_endpoint(client):
    resp = client.get("/api/presets")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["presets"] == PRESETS
    assert body["page_sizes"] == PAGE_SIZES
    ids = {p["id"] for p in body["presets"]}
    assert {"logo_sharp", "sketch_drawing", "laser_stamp", "technical_cad", "color_logo", "color_illustration"} <= ids


def test_index_route(client):
    template_path = Path(__file__).resolve().parent.parent / "vektorstudio" / "templates" / "index.html"
    if not template_path.is_file():
        pytest.skip("index.html template not yet present")
    resp = client.get("/?lang=de")
    assert resp.status_code == 200
    assert "text/html" in resp.content_type
    assert "vs_lang=de" in resp.headers.get("Set-Cookie", "")


# ---------------------------------------------------------------------------
# B&W Potrace vectorization
# ---------------------------------------------------------------------------


def test_bw_vectorize_all_formats(client, potrace_bin, bw_logo_png):
    if potrace_bin is None:
        pytest.skip("Potrace binary not available")

    resp = client.post(
        "/api/vectorize",
        data={
            "mode": "bw",
            "file": _upload_file(bw_logo_png, "My Logo.png"),
            "threshold": "50",
            "turdsize": "2",
            "color": "#1a2b3c",
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200, resp.get_json()
    payload = resp.get_json()
    job_id = payload["id"]
    assert payload["mode"] == "bw"
    assert payload["formats"] == ["svg", "pdf", "eps", "ps", "dxf"]
    assert payload["paths"] > 0
    assert payload["svg_bytes"] > 0
    assert payload["preview_url"] == f"/api/jobs/{job_id}/preview.svg"

    # Preview SVG contains custom fill color
    prev = client.get(payload["preview_url"])
    assert prev.status_code == 200
    assert prev.mimetype == "image/svg+xml"
    svg_text = prev.get_data(as_text=True)
    assert "#1a2b3c" in svg_text

    # Download all 5 supported B&W formats
    expected_prefixes = {
        "svg": b"<svg",
        "pdf": b"%PDF-",
        "eps": b"%!PS-Adobe-",
        "ps": b"%!PS-Adobe-",
        "dxf": b"SECTION",
    }
    for fmt, marker in expected_prefixes.items():
        dl = client.get(f"/api/jobs/{job_id}/download/{fmt}")
        assert dl.status_code == 200, f"format {fmt} failed: {dl.status_code}"
        raw = dl.get_data()
        assert len(raw) > 50
        assert marker in raw[:512]
        assert f'filename="My_Logo.{fmt}"' in dl.headers.get("Content-Disposition", "") or (
            f"My_Logo.{fmt}" in dl.headers.get("Content-Disposition", "")
        )


def test_bw_tight_crop_and_white_background(client, potrace_bin, bw_logo_png):
    if potrace_bin is None:
        pytest.skip("Potrace binary not available")

    resp = client.post(
        "/api/vectorize",
        data={
            "mode": "bw",
            "file": _upload_file(bw_logo_png, "logo.png"),
            "crop": "true",
            "white_background": "true",
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["cropped"] is True
    assert body["width"] < body["input_width"]
    assert body["height"] < body["input_height"]

    svg_text = client.get(body["preview_url"]).get_data(as_text=True)
    assert 'fill="#ffffff"' in svg_text


def test_bw_line_weight_morphology_and_invert(client, potrace_bin, bw_logo_png):
    if potrace_bin is None:
        pytest.skip("Potrace binary not available")

    # Erode (-2) vs dilate (+2) should both succeed and produce valid SVGs
    for lw in ("-2", "0", "2"):
        resp = client.post(
            "/api/vectorize",
            data={
                "mode": "bw",
                "file": _upload_file(bw_logo_png, f"lw_{lw}.png"),
                "line_weight": lw,
            },
            content_type="multipart/form-data",
        )
        assert resp.status_code == 200
        assert resp.get_json()["paths"] > 0

    # Invert flips foreground/background
    inv = client.post(
        "/api/vectorize",
        data={
            "mode": "bw",
            "file": _upload_file(bw_logo_png, "inverted.png"),
            "invert": "1",
        },
        content_type="multipart/form-data",
    )
    assert inv.status_code == 200
    assert inv.get_json()["paths"] > 0


def test_bw_transparent_and_blank_png(client, potrace_bin, transparent_png, blank_png):
    if potrace_bin is None:
        pytest.skip("Potrace binary not available")

    r_trans = client.post(
        "/api/vectorize",
        data={"mode": "bw", "file": _upload_file(transparent_png, "alpha.png")},
        content_type="multipart/form-data",
    )
    assert r_trans.status_code == 200
    assert r_trans.get_json()["paths"] >= 1

    r_blank = client.post(
        "/api/vectorize",
        data={"mode": "bw", "file": _upload_file(blank_png, "blank.png")},
        content_type="multipart/form-data",
    )
    assert r_blank.status_code == 200
    assert r_blank.get_json()["paths"] == 0


@pytest.mark.parametrize(
    ("unit", "width", "height", "dpi", "target_mode", "expected_mm_snippet"),
    [
        ("mm", "100", "50", "96", "fit", 'width="100.0000mm"'),
        ("cm", "10", "5", "96", "fit", 'width="100.0000mm"'),
        ("in", "4", "2", "96", "stretch", 'width="101.6000mm"'),
        ("px", "1181", "591", "300", "fit", "mm"),
    ],
)
def test_bw_fixed_export_sizes(
    client,
    potrace_bin,
    bw_logo_png,
    unit,
    width,
    height,
    dpi,
    target_mode,
    expected_mm_snippet,
):
    if potrace_bin is None:
        pytest.skip("Potrace binary not available")

    resp = client.post(
        "/api/vectorize",
        data={
            "mode": "bw",
            "file": _upload_file(bw_logo_png, "sized.png"),
            "crop": "true",
            "target_enabled": "true",
            "target_unit": unit,
            "target_width": width,
            "target_height": height,
            "target_dpi": dpi,
            "target_mode": target_mode,
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["target_unit"] == unit
    assert body["target_mode"] == target_mode

    svg_text = client.get(body["preview_url"]).get_data(as_text=True)
    assert expected_mm_snippet in svg_text

    # PostScript should also embed PageSize when target sizing is enabled
    ps_resp = client.get(f"/api/jobs/{body['id']}/download/ps")
    assert ps_resp.status_code == 200
    assert b"setpagedevice" in ps_resp.get_data()


# ---------------------------------------------------------------------------
# Color VTracer vectorization (mocked + real when installed)
# ---------------------------------------------------------------------------


def test_color_vtracer_mocked_and_format_restriction(client, fake_vtracer, color_shapes_png):
    resp = client.post(
        "/api/vectorize",
        data={
            "mode": "color",
            "file": _upload_file(color_shapes_png, "shapes.png"),
            "colormode": "color",
            "hierarchical": "stacked",
            "trace_mode": "spline",
            "white_background": "true",
            "target_enabled": "true",
            "target_unit": "mm",
            "target_width": "120",
            "target_height": "90",
            "target_mode": "stretch",
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200, resp.get_json()
    body = resp.get_json()
    job_id = body["id"]
    assert body["mode"] == "color"
    assert body["formats"] == ["svg"]
    assert body["paths"] == 2
    assert len(fake_vtracer) == 1

    # SVG preview & download succeed
    svg_text = client.get(body["preview_url"]).get_data(as_text=True)
    assert 'viewBox="0 0 160 120"' in svg_text
    assert 'width="120.0000mm"' in svg_text
    assert 'preserveAspectRatio="none"' in svg_text
    assert 'fill="#ffffff"' in svg_text

    dl_svg = client.get(f"/api/jobs/{job_id}/download/svg")
    assert dl_svg.status_code == 200

    # Non-SVG formats must be rejected with 400 for color jobs
    for unsupported in ("pdf", "eps", "ps", "dxf"):
        bad = client.get(f"/api/jobs/{job_id}/download/{unsupported}")
        assert bad.status_code == 400
        assert "error" in bad.get_json()


@pytest.mark.skipif(not is_vtracer_available(), reason="vtracer package not installed")
def test_color_vtracer_real_engine(client, color_shapes_png):
    resp = client.post(
        "/api/vectorize",
        data={
            "mode": "color",
            "file": _upload_file(color_shapes_png, "real_color.png"),
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["mode"] == "color"
    assert body["paths"] > 0


# ---------------------------------------------------------------------------
# PDF page-size reference (/api/pdf-size)
# ---------------------------------------------------------------------------


def test_pdf_size_valid_and_invalid(app_factory, sample_pdf_bytes):
    app = app_factory(pdf_ref_max_bytes=1024)
    client = app.test_client()

    # Missing file
    assert client.post("/api/pdf-size").status_code == 400

    # Empty PDF
    r_empty = client.post(
        "/api/pdf-size",
        data={"file": _upload_file(b"", "empty.pdf")},
        content_type="multipart/form-data",
    )
    assert r_empty.status_code == 400

    # Invalid header
    r_bad = client.post(
        "/api/pdf-size",
        data={"file": _upload_file(b"NOT_A_PDF_HEADER", "fake.pdf")},
        content_type="multipart/form-data",
    )
    assert r_bad.status_code == 400

    # Oversized PDF (> 1024 bytes)
    r_big = client.post(
        "/api/pdf-size",
        data={"file": _upload_file(b"%PDF-1.4\n" + b"0" * 2048, "big.pdf")},
        content_type="multipart/form-data",
    )
    assert r_big.status_code == 413

    # Valid minimal PDF (when pdfinfo is installed)
    if is_pdfinfo_available():
        r_ok = client.post(
            "/api/pdf-size",
            data={"file": _upload_file(sample_pdf_bytes, "ref.pdf")},
            content_type="multipart/form-data",
        )
        assert r_ok.status_code == 200, r_ok.get_json()
        info = r_ok.get_json()
        assert abs(info["width_mm"] - 100.0) < 0.2
        assert abs(info["height_mm"] - 50.0) < 0.2
        assert info["pages"] == 1


# ---------------------------------------------------------------------------
# Batch ZIP download (/api/batch/download)
# ---------------------------------------------------------------------------


def test_batch_zip_duplicate_filenames_and_errors(
    client, potrace_bin, fake_vtracer, bw_logo_png, color_shapes_png
):
    if potrace_bin is None:
        pytest.skip("Potrace binary not available")

    # Create two B&W jobs with the exact same filename
    r1 = client.post(
        "/api/vectorize",
        data={"mode": "bw", "file": _upload_file(bw_logo_png, "dup.png")},
        content_type="multipart/form-data",
    )
    r2 = client.post(
        "/api/vectorize",
        data={"mode": "bw", "file": _upload_file(bw_logo_png, "dup.png")},
        content_type="multipart/form-data",
    )
    id1, id2 = r1.get_json()["id"], r2.get_json()["id"]

    # Create one color job
    r3 = client.post(
        "/api/vectorize",
        data={"mode": "color", "file": _upload_file(color_shapes_png, "dup.png")},
        content_type="multipart/form-data",
    )
    id3 = r3.get_json()["id"]

    # Batch SVG with all 3 jobs -> disambiguated filenames dup.svg, dup-2.svg, dup-3.svg
    zip_resp = client.post("/api/batch/download", json={"ids": [id1, id2, id3], "format": "svg"})
    assert zip_resp.status_code == 200
    assert zip_resp.mimetype == "application/zip"
    with zipfile.ZipFile(io.BytesIO(zip_resp.get_data())) as zf:
        names = sorted(zf.namelist())
        assert names == ["dup-2.svg", "dup-3.svg", "dup.svg"]

    # Mixed B&W + Color requesting PDF -> 400 format mismatch
    mixed_pdf = client.post("/api/batch/download", json={"ids": [id1, id3], "format": "pdf"})
    assert mixed_pdf.status_code == 400

    # Unknown / expired job ID -> 404
    unknown = client.post(
        "/api/batch/download",
        json={"ids": ["0" * 32], "format": "svg"},
    )
    assert unknown.status_code == 404

    # Duplicate IDs in request -> 400
    dup_ids = client.post("/api/batch/download", json={"ids": [id1, id1], "format": "svg"})
    assert dup_ids.status_code == 400


# ---------------------------------------------------------------------------
# JobStore multi-worker lease safety & overflow pruning
# ---------------------------------------------------------------------------


def test_jobstore_lease_prevents_cleanup_and_delete(tmp_path: Path):
    store = JobStore(tmp_path / "store", ttl_seconds=10, max_jobs=2)

    def _make_record(created: float) -> JobRecord:
        jid, jdir = store.allocate_job_dir()
        (jdir / "output.svg").write_text("<svg/>", encoding="utf-8")
        rec = JobRecord(
            id=jid,
            mode="bw",
            dir=jdir,
            created=created,
            name="test.png",
            settings={},
            width=10,
            height=10,
            input_width=10,
            input_height=10,
            content_width=10.0,
            content_height=10.0,
            resized=False,
            paths=1,
            svg_bytes=6,
        )
        store.create_job(rec)
        return rec

    now = time.time()
    active_rec = _make_record(now)
    acquired = store.acquire_job(active_rec.id, lease_seconds=60)
    assert acquired is not None

    # Even if we call delete_job while leased, the job & directory must remain intact
    assert store.delete_job(active_rec.id) is True
    assert store.get_job(active_rec.id) is not None
    assert active_rec.dir.is_dir()

    # Backdate created timestamp past TTL, then run cleanup_expired while still leased
    with store._connect() as conn:
        conn.execute("UPDATE jobs SET created = ? WHERE id = ?", (now - 100, active_rec.id))
    assert store.cleanup_expired() == 0
    assert store.get_job(active_rec.id) is not None

    # Release lease -> cleanup_expired now removes it and deletes directory
    store.release_job(active_rec.id)
    assert store.cleanup_expired() == 1
    assert store.get_job(active_rec.id) is None
    assert not active_rec.dir.exists()


def test_jobstore_prune_overflow(tmp_path: Path):
    store = JobStore(tmp_path / "overflow", ttl_seconds=600, max_jobs=2)
    now = time.time()
    ids: list[str] = []
    for offset in (0, 1, 2, 3):
        jid, jdir = store.allocate_job_dir()
        rec = JobRecord(
            id=jid,
            mode="bw",
            dir=jdir,
            created=now + offset,
            name=f"img_{offset}.png",
            settings={},
            width=10,
            height=10,
            input_width=10,
            input_height=10,
            content_width=10.0,
            content_height=10.0,
            resized=False,
            paths=1,
            svg_bytes=6,
        )
        store.create_job(rec)
        ids.append(jid)

    removed = store.prune_overflow()
    assert removed == 2
    assert store.get_job(ids[0]) is None
    assert store.get_job(ids[1]) is None
    assert store.get_job(ids[2]) is not None
    assert store.get_job(ids[3]) is not None


# ---------------------------------------------------------------------------
# i18n language detection
# ---------------------------------------------------------------------------


def test_i18n_language_detection(app):
    with app.test_request_context("/?lang=de"):
        from flask import request

        assert detect_lang(request) == "de"

    with app.test_request_context("/", headers={"Cookie": "vs_lang=de"}):
        from flask import request

        assert detect_lang(request) == "de"

    with app.test_request_context("/", headers={"Accept-Language": "fr-FR,de-DE;q=0.9,en;q=0.5"}):
        from flask import request

        assert detect_lang(request) == "de"

    with app.test_request_context("/", headers={"Accept-Language": "fr-FR,es;q=0.8"}):
        from flask import request

        assert detect_lang(request) == "en"

    assert "Ungültige" in t("err.invalid_origin", "de")
    assert "Invalid" in t("err.invalid_origin", "en")


# ---------------------------------------------------------------------------
# Frontend/Backend contract test: preset IDs in app.js I18N
# ---------------------------------------------------------------------------


def test_presets_contract_with_frontend_i18n():
    """Every backend preset id must exist in both I18N.en.presets and I18N.de.presets."""
    app_js = Path(__file__).resolve().parent.parent / "vektorstudio" / "static" / "app.js"
    assert app_js.is_file(), "vektorstudio/static/app.js must exist"
    source = app_js.read_text(encoding="utf-8")

    # Extract the two `presets: { ... }` blocks inside I18N.en and I18N.de
    blocks = re.findall(r"\bpresets\s*:\s*\{([^}]*)\}", source, flags=re.DOTALL)
    assert len(blocks) >= 2, "Expected presets blocks for both EN and DE in app.js"

    en_keys = set(re.findall(r"([A-Za-z0-9_]+)\s*:", blocks[0]))
    de_keys = set(re.findall(r"([A-Za-z0-9_]+)\s*:", blocks[1]))

    backend_ids = {p["id"] for p in PRESETS}
    assert backend_ids <= en_keys, f"Missing preset IDs in I18N.en.presets: {backend_ids - en_keys}"
    assert backend_ids <= de_keys, f"Missing preset IDs in I18N.de.presets: {backend_ids - de_keys}"


# ---------------------------------------------------------------------------
# DELETE /api/jobs/<id> lifecycle
# ---------------------------------------------------------------------------


def test_delete_job_lifecycle(client, potrace_bin, bw_logo_png):
    if potrace_bin is None:
        pytest.skip("Potrace binary not available")

    vec = client.post(
        "/api/vectorize",
        data={"mode": "bw", "file": _upload_file(bw_logo_png, "del.png")},
        content_type="multipart/form-data",
    )
    assert vec.status_code == 200
    job_id = vec.get_json()["id"]

    # First DELETE returns 204 No Content
    del1 = client.delete(f"/api/jobs/{job_id}")
    assert del1.status_code == 204
    assert del1.get_data() == b""

    # Subsequent GET preview, GET download, and DELETE return 404
    assert client.get(f"/api/jobs/{job_id}/preview.svg").status_code == 404
    assert client.get(f"/api/jobs/{job_id}/download/svg").status_code == 404
    assert client.delete(f"/api/jobs/{job_id}").status_code == 404


# ---------------------------------------------------------------------------
# Preprocessing: downscaling (max_dimension) & max_image_pixels rejection
# ---------------------------------------------------------------------------


def test_prepare_bw_bitmap_downscaling_and_pixel_limit(tmp_path: Path):
    img = Image.new("RGB", (400, 200), (255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    raw = buf.getvalue()

    # Downscales when max(width, height) > max_dimension
    prep = prepare_bw_bitmap(
        raw,
        {"threshold": 50},
        tmp_path / "scaled.pbm",
        max_image_pixels=1_000_000,
        max_dimension=100,
    )
    assert prep.resized is True
    assert prep.width == 100
    assert prep.height == 50

    # Rejects when width * height > max_image_pixels
    with pytest.raises(ImageValidationError) as exc_info:
        prepare_bw_bitmap(
            raw,
            {"threshold": 50},
            tmp_path / "too_many.pbm",
            max_image_pixels=10_000,
            max_dimension=5000,
        )
    assert exc_info.value.message_key == "err.image_too_many_pixels"
