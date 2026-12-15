"""Shared pytest fixtures and synthetic test assets for VektorStudio."""

from __future__ import annotations

import io
import sys
import types
from pathlib import Path
from typing import Any

import pytest
from PIL import Image, ImageDraw

from vektorstudio import Config, create_app
from vektorstudio.config import discover_potrace_bin


def find_potrace_bin() -> Path | None:
    """Locate Potrace via POTRACE_BIN, vendor/potrace/bin/potrace, or system PATH."""
    found = discover_potrace_bin()
    if found is not None and found.is_file():
        return found
    return None


def make_minimal_pdf(width_pt: float = 283.465, height_pt: float = 141.732) -> bytes:
    """Build a valid single-page PDF with exact MediaBox dimensions for pdfinfo."""
    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            f"3 0 obj\n<< /Type /Page /Parent 2 0 R "
            f"/MediaBox [0 0 {width_pt:.3f} {height_pt:.3f}] >>\nendobj\n"
        ).encode("ascii"),
    ]
    buf = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = [0]
    for obj in objects:
        offsets.append(len(buf))
        buf.extend(obj)

    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    buf.extend(
        (
            f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(buf)


def make_config(tmp_path: Path, **overrides: Any) -> Config:
    """Create an isolated test Config rooted in tmp_path."""
    job_root = tmp_path / "jobs"
    job_root.mkdir(mode=0o700, parents=True, exist_ok=True)
    defaults: dict[str, Any] = {
        "job_root": job_root,
        "potrace_bin": find_potrace_bin(),
        "rate_limit_enabled": False,
        "concurrency": 4,
    }
    defaults.update(overrides)
    return Config(**defaults)


@pytest.fixture
def potrace_bin() -> Path | None:
    return find_potrace_bin()


@pytest.fixture
def app_factory(tmp_path: Path):
    """Factory fixture to build isolated Flask apps with custom Config overrides."""

    def _factory(**overrides: Any):
        cfg = make_config(tmp_path, **overrides)
        app = create_app(cfg, start_cleanup_thread=False)
        app.config["TESTING"] = True
        return app

    return _factory


@pytest.fixture
def app(app_factory):
    return app_factory()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def bw_logo_png() -> bytes:
    """200x160 white canvas with crisp black shapes and margins for --tight testing."""
    img = Image.new("RGB", (200, 160), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([40, 30, 110, 110], fill=(0, 0, 0))
    draw.ellipse([115, 45, 165, 95], fill=(0, 0, 0))
    draw.line([45, 125, 160, 125], fill=(0, 0, 0), width=6)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def transparent_png() -> bytes:
    """120x120 transparent RGBA PNG with an opaque black square."""
    img = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rectangle([30, 30, 90, 90], fill=(0, 0, 0, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def color_shapes_png() -> bytes:
    """160x120 RGB PNG with distinct red, green, and blue geometric shapes."""
    img = Image.new("RGB", (160, 120), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([15, 15, 70, 70], fill=(220, 40, 40))
    draw.ellipse([85, 20, 145, 80], fill=(30, 160, 70))
    draw.polygon([(40, 105), (80, 75), (120, 105)], fill=(40, 90, 220))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def blank_png() -> bytes:
    """64x64 pure white PNG."""
    img = Image.new("RGB", (64, 64), (255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def sample_pdf_bytes() -> bytes:
    """Minimal valid 1-page PDF sized 100mm x 50mm."""
    return make_minimal_pdf(283.465, 141.732)


@pytest.fixture
def fake_vtracer(monkeypatch: pytest.MonkeyPatch):
    """Install a lightweight mock `vtracer` module for deterministic color-engine tests."""
    calls: list[dict[str, Any]] = []

    def convert_image_to_svg_py(input_path: str, output_path: str, **kwargs: Any) -> None:
        calls.append({"input_path": input_path, "output_path": output_path, **kwargs})
        svg = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="160" height="120">\n'
            '  <path d="M15 15 H70 V70 H15 Z" fill="#dc2828"/>\n'
            '  <path d="M85 20 H145 V80 H85 Z" fill="#1ea046"/>\n'
            "</svg>\n"
        )
        Path(output_path).write_text(svg, encoding="utf-8")

    fake_mod = types.ModuleType("vtracer")
    fake_mod.convert_image_to_svg_py = convert_image_to_svg_py  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "vtracer", fake_mod)
    monkeypatch.setattr(
        "vektorstudio.engines.vtracer_engine.is_vtracer_available",
        lambda: True,
    )
    return calls
