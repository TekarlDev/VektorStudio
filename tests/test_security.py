"""Adversarial security tests for VektorStudio."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from PIL import Image

from vektorstudio.security import (
    DEFAULT_CSP,
    SVG_PREVIEW_CSP,
    SQLiteRateLimiter,
    get_client_ip,
    safe_stem,
    validate_job_id,
)


def _upload_file(data: bytes, filename: str = "logo.png"):
    return (io.BytesIO(data), filename)


# ---------------------------------------------------------------------------
# CSRF / Origin / Sec-Fetch-Site protection
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("headers",),
    [
        ({"Origin": "https://evil.example"},),
        ({"Origin": "javascript:alert(1)"},),
        ({"Sec-Fetch-Site": "cross-site"},),
        ({"Sec-Fetch-Site": "same-site"},),
    ],
)
def test_csrf_rejection_on_mutating_endpoints(client, bw_logo_png, headers):
    r_vec = client.post(
        "/api/vectorize",
        data={"mode": "bw", "file": _upload_file(bw_logo_png)},
        content_type="multipart/form-data",
        headers=headers,
    )
    assert r_vec.status_code == 403

    r_batch = client.post(
        "/api/batch/download",
        json={"ids": ["a" * 32], "format": "svg"},
        headers=headers,
    )
    assert r_batch.status_code == 403

    r_pdf = client.post(
        "/api/pdf-size",
        data={"file": _upload_file(b"%PDF-1.4\n", "ref.pdf")},
        content_type="multipart/form-data",
        headers=headers,
    )
    assert r_pdf.status_code == 403

    r_del = client.delete(f"/api/jobs/{'a' * 32}", headers=headers)
    assert r_del.status_code == 403


def test_same_origin_allowed(client, potrace_bin, bw_logo_png):
    if potrace_bin is None:
        pytest.skip("Potrace binary not available")

    resp = client.post(
        "/api/vectorize",
        data={"mode": "bw", "file": _upload_file(bw_logo_png)},
        content_type="multipart/form-data",
        headers={
            "Origin": "http://localhost",
            "Sec-Fetch-Site": "same-origin",
        },
    )
    assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Rate limiting (SQLiteRateLimiter + HTTP 429 + Retry-After)
# ---------------------------------------------------------------------------


def test_rate_limiter_unit(tmp_path: Path):
    rl = SQLiteRateLimiter(tmp_path / "rl.sqlite3")
    ok1, wait1 = rl.check("vectorize", "198.51.100.1", limit=2, window_seconds=60)
    ok2, wait2 = rl.check("vectorize", "198.51.100.1", limit=2, window_seconds=60)
    ok3, wait3 = rl.check("vectorize", "198.51.100.1", limit=2, window_seconds=60)
    ok_other, _ = rl.check("vectorize", "198.51.100.2", limit=2, window_seconds=60)

    assert (ok1, wait1) == (True, 0)
    assert (ok2, wait2) == (True, 0)
    assert ok3 is False and 1 <= wait3 <= 60
    assert ok_other is True


def test_rate_limiting_http_429_and_retry_after(app_factory, potrace_bin, bw_logo_png):
    if potrace_bin is None:
        pytest.skip("Potrace binary not available")

    app = app_factory(rate_limit_enabled=True, rate_limit_vectorize_per_min=2)
    client = app.test_client()

    for _ in range(2):
        r = client.post(
            "/api/vectorize",
            data={"mode": "bw", "file": _upload_file(bw_logo_png)},
            content_type="multipart/form-data",
        )
        assert r.status_code == 200

    blocked = client.post(
        "/api/vectorize",
        data={"mode": "bw", "file": _upload_file(bw_logo_png)},
        content_type="multipart/form-data",
    )
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers
    assert int(blocked.headers["Retry-After"]) >= 1


def test_download_rate_limiting_and_svg_sandbox_csp(app_factory, potrace_bin, bw_logo_png):
    if potrace_bin is None:
        pytest.skip("Potrace binary not available")

    app = app_factory(
        rate_limit_enabled=True,
        rate_limit_vectorize_per_min=10,
        rate_limit_download_per_min=2,
    )
    client = app.test_client()

    vec = client.post(
        "/api/vectorize",
        data={"mode": "bw", "file": _upload_file(bw_logo_png)},
        content_type="multipart/form-data",
    )
    assert vec.status_code == 200
    job_id = vec.get_json()["id"]

    # First two downloads succeed; SVG download carries sandboxed SVG CSP
    dl1 = client.get(f"/api/jobs/{job_id}/download/svg")
    assert dl1.status_code == 200
    assert dl1.headers["Content-Security-Policy"] == SVG_PREVIEW_CSP
    assert "sandbox" in dl1.headers["Content-Security-Policy"]

    dl2 = client.get(f"/api/jobs/{job_id}/download/svg")
    assert dl2.status_code == 200

    # Third download within the window is rate-limited with 429 + Retry-After
    dl3 = client.get(f"/api/jobs/{job_id}/download/svg")
    assert dl3.status_code == 429
    assert "Retry-After" in dl3.headers
    assert int(dl3.headers["Retry-After"]) >= 1


# ---------------------------------------------------------------------------
# X-Forwarded-For spoofing vs trusted_proxies
# ---------------------------------------------------------------------------


def test_xff_spoofing_ignored_when_untrusted_and_honored_when_trusted(app):
    from flask import request

    with app.test_request_context(
        "/",
        environ_base={"REMOTE_ADDR": "10.0.0.5"},
        headers={"X-Forwarded-For": "203.0.113.9, 198.51.100.7"},
    ):
        assert get_client_ip(request, trusted_proxies=0) == "10.0.0.5"
        assert get_client_ip(request, trusted_proxies=1) == "198.51.100.7"
        assert get_client_ip(request, trusted_proxies=2) == "203.0.113.9"
        # When fewer hops are present than trusted_proxies, do NOT trust hops[0]
        assert get_client_ip(request, trusted_proxies=3) == "10.0.0.5"


def test_xff_spoofing_cannot_bypass_rate_limit_when_trusted_proxies_zero(
    app_factory, potrace_bin, bw_logo_png
):
    if potrace_bin is None:
        pytest.skip("Potrace binary not available")

    app = app_factory(
        rate_limit_enabled=True,
        rate_limit_vectorize_per_min=1,
        trusted_proxies=0,
    )
    client = app.test_client()

    r1 = client.post(
        "/api/vectorize",
        data={"mode": "bw", "file": _upload_file(bw_logo_png)},
        content_type="multipart/form-data",
        headers={"X-Forwarded-For": "1.1.1.1"},
    )
    assert r1.status_code == 200

    # Changing X-Forwarded-For must NOT bypass rate limit when trusted_proxies=0
    r2 = client.post(
        "/api/vectorize",
        data={"mode": "bw", "file": _upload_file(bw_logo_png)},
        content_type="multipart/form-data",
        headers={"X-Forwarded-For": "2.2.2.2"},
    )
    assert r2.status_code == 429


# ---------------------------------------------------------------------------
# Path traversal & job_id validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "bad_id",
    [
        "../etc/passwd",
        "%2e%2e%2fetc%2fpasswd",
        "not-a-valid-hex-id",
        "A" * 32,  # uppercase rejected
        "a" * 31,  # too short
        "a" * 33,  # too long
    ],
)
def test_path_traversal_and_invalid_job_ids_rejected(client, bad_id):
    assert validate_job_id(bad_id) is False
    assert client.get(f"/api/jobs/{bad_id}/preview.svg").status_code == 404
    assert client.get(f"/api/jobs/{bad_id}/download/svg").status_code == 404
    assert client.delete(f"/api/jobs/{bad_id}").status_code == 404

    batch = client.post("/api/batch/download", json={"ids": [bad_id], "format": "svg"})
    assert batch.status_code == 400


# ---------------------------------------------------------------------------
# Security headers & sandboxed SVG CSP
# ---------------------------------------------------------------------------


def test_security_headers_and_sandboxed_svg_csp(client, potrace_bin, bw_logo_png):
    resp = client.get("/healthz")
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert resp.headers["Referrer-Policy"] == "no-referrer"
    assert resp.headers["Content-Security-Policy"] == DEFAULT_CSP

    if potrace_bin is None:
        pytest.skip("Potrace binary not available")

    vec = client.post(
        "/api/vectorize",
        data={"mode": "bw", "file": _upload_file(bw_logo_png)},
        content_type="multipart/form-data",
    )
    assert vec.status_code == 200
    preview = client.get(vec.get_json()["preview_url"])
    assert preview.status_code == 200
    assert preview.headers["Content-Security-Policy"] == SVG_PREVIEW_CSP
    assert "sandbox" in preview.headers["Content-Security-Policy"]
    assert preview.headers["X-Content-Type-Options"] == "nosniff"
    assert preview.headers["Cache-Control"] == "no-store"


# ---------------------------------------------------------------------------
# Upload validation & filename sanitization
# ---------------------------------------------------------------------------


def test_upload_validation_oversized_corrupt_empty(app_factory, potrace_bin):
    if potrace_bin is None:
        pytest.skip("Potrace binary not available")

    app = app_factory(max_upload_bytes=1024)
    client = app.test_client()

    # Empty file -> 400
    r_empty = client.post(
        "/api/vectorize",
        data={"mode": "bw", "file": _upload_file(b"", "empty.png")},
        content_type="multipart/form-data",
    )
    assert r_empty.status_code == 400

    # Corrupted / non-image bytes -> 400
    r_corrupt = client.post(
        "/api/vectorize",
        data={"mode": "bw", "file": _upload_file(b"not-an-image-at-all", "broken.png")},
        content_type="multipart/form-data",
    )
    assert r_corrupt.status_code == 400

    # Oversized upload (> 1024 bytes) -> 413
    r_large = client.post(
        "/api/vectorize",
        data={"mode": "bw", "file": _upload_file(b"\x89PNG\r\n\x1a\n" + b"0" * 2048, "huge.png")},
        content_type="multipart/form-data",
    )
    assert r_large.status_code == 413


def test_filename_sanitization_unit_and_download(client, potrace_bin, bw_logo_png):
    assert safe_stem("../../etc/passwd.png") == "passwd"
    assert safe_stem("..\\..\\windows\\system32\\cmd.exe") == "cmd"
    assert safe_stem("..hidden\x00\r\n.png") == "hidden"
    assert safe_stem("...") == "vektor"
    assert len(safe_stem("a" * 300 + ".png")) <= 120

    if potrace_bin is None:
        pytest.skip("Potrace binary not available")

    vec = client.post(
        "/api/vectorize",
        data={"mode": "bw", "file": _upload_file(bw_logo_png, "../../etc/passwd.png")},
        content_type="multipart/form-data",
    )
    assert vec.status_code == 200
    dl = client.get(f"/api/jobs/{vec.get_json()['id']}/download/svg")
    assert dl.status_code == 200
    cd = dl.headers.get("Content-Disposition", "")
    assert "passwd.svg" in cd
    assert ".." not in cd
    assert "/" not in cd


def test_disallowed_image_formats_rejected(client, potrace_bin):
    """Valid Pillow formats outside the strict allowlist (e.g. PPM, ICO) must be rejected."""
    if potrace_bin is None:
        pytest.skip("Potrace binary not available")

    img = Image.new("RGB", (32, 32), (0, 0, 0))
    for fmt, ext in (("PPM", "ppm"), ("ICO", "ico")):
        buf = io.BytesIO()
        img.save(buf, format=fmt)
        resp = client.post(
            "/api/vectorize",
            data={"mode": "bw", "file": _upload_file(buf.getvalue(), f"sample.{ext}")},
            content_type="multipart/form-data",
        )
        assert resp.status_code == 400, f"Expected 400 for disallowed format {fmt}, got {resp.status_code}"
        assert "error" in resp.get_json()


def test_long_upload_filename_safely_truncated(client, potrace_bin, bw_logo_png):
    """Upload filenames longer than 255 chars are safely truncated in metadata and downloads."""
    if potrace_bin is None:
        pytest.skip("Potrace binary not available")

    long_name = ("a" * 400) + ".png"
    vec = client.post(
        "/api/vectorize",
        data={"mode": "bw", "file": _upload_file(bw_logo_png, long_name)},
        content_type="multipart/form-data",
    )
    assert vec.status_code == 200
    body = vec.get_json()
    assert len(body["name"]) <= 255

    dl = client.get(f"/api/jobs/{body['id']}/download/svg")
    assert dl.status_code == 200
    cd = dl.headers.get("Content-Disposition", "")
    assert ".svg" in cd
    assert len(cd) < 200
