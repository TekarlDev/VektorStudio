"""Potrace black-and-white vectorization engine (SVG, PDF, EPS, PS, DXF)."""

from __future__ import annotations

import shutil
import subprocess
import threading
import uuid
from pathlib import Path
from typing import Any

from vektorstudio.engines.svg_utils import (
    extract_viewbox,
    inject_svg_background,
    svg_physical_size,
    svg_pixel_size,
    svg_pixel_units,
)

FORMATS: dict[str, tuple[str, str]] = {
    "svg": ("image/svg+xml", "svg"),
    "pdf": ("application/pdf", "pdf"),
    "eps": ("application/postscript", "eps"),
    "ps": ("application/postscript", "ps"),
    "dxf": ("application/dxf", "dxf"),
}


class PotraceError(RuntimeError):
    """Raised when Potrace execution fails, times out, or slots are exhausted."""

    def __init__(
        self,
        message_key: str,
        *,
        detail: str | None = None,
        status: int = 500,
    ) -> None:
        super().__init__(detail or message_key)
        self.message_key = message_key
        self.detail = detail
        self.status = status


def set_ps_page_size(path: Path, width_mm: float, height_mm: float) -> None:
    """Embed an explicit PostScript PageSize (Potrace only emits a BoundingBox)."""
    width_pt = width_mm * 72.0 / 25.4
    height_pt = height_mm * 72.0 / 25.4
    command = f"<< /PageSize [{width_pt:.4f} {height_pt:.4f}] >> setpagedevice\n".encode()
    data = path.read_bytes()
    marker = b"%%BeginSetup\n"
    if marker in data:
        data = data.replace(marker, marker + command, 1)
    else:
        data = data.replace(b"%%EndComments\n", b"%%EndComments\n" + command, 1)
    path.write_bytes(data)


def _wrap_with_prlimit(cmd: list[str], cpu_seconds: int, max_file_bytes: int) -> list[str]:
    """Wrap a subprocess command with `prlimit` when available (avoids unsafe preexec_fn)."""
    prlimit = shutil.which("prlimit")
    if prlimit:
        return [
            prlimit,
            f"--cpu={cpu_seconds}",
            f"--fsize={max_file_bytes}",
            "--",
            *cmd,
        ]
    return cmd


class PotraceEngine:
    """Thread-safe wrapper around the Potrace CLI with bounded concurrency."""

    def __init__(
        self,
        potrace_bin: Path | None,
        *,
        concurrency: int = 2,
        timeout_seconds: int = 120,
        max_svg_bytes: int = 50 * 1024 * 1024,
        max_download_bytes: int = 100 * 1024 * 1024,
    ) -> None:
        self.potrace_bin = potrace_bin
        self.timeout_seconds = timeout_seconds
        self.max_svg_bytes = max_svg_bytes
        self.max_download_bytes = max_download_bytes
        self._slots = threading.BoundedSemaphore(max(1, concurrency))

    @property
    def available(self) -> bool:
        return self.potrace_bin is not None and self.potrace_bin.is_file()

    def measure_tight_size(
        self,
        job_dir: Path,
        settings: dict[str, Any],
        *,
        content_width: int = 1,
    ) -> tuple[float, float] | None:
        """Return Potrace's actual tight vector bounding box (after turdsize filtering)."""
        if not self.available or self.potrace_bin is None:
            return None
        if int(settings.get("turdsize", 0)) == 0 or content_width <= 0:
            return None

        temp_output = job_dir / f".tight-{uuid.uuid4().hex}.svg"
        cmd = [
            str(self.potrace_bin),
            "-b",
            "svg",
            "-o",
            str(temp_output),
            "-t",
            str(settings["turdsize"]),
            "-a",
            f'{float(settings["alphamax"]):.3f}',
            "-O",
            f'{float(settings["opttolerance"]):.3f}',
            "-C",
            str(settings["color"]),
            "--tight",
            "--group",
            "--",
            str(job_dir / "input.pbm"),
        ]

        if not self._slots.acquire(timeout=5.0):
            return None
        try:
            wrapped_cmd = _wrap_with_prlimit(
                cmd,
                cpu_seconds=self.timeout_seconds + 5,
                max_file_bytes=self.max_download_bytes + 1_048_576,
            )
            result = subprocess.run(
                wrapped_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=self.timeout_seconds,
                check=False,
            )
            if result.returncode != 0 or not temp_output.exists():
                return None
            with temp_output.open("rb") as handle:
                head = handle.read(4096).decode("utf-8", errors="replace")
            vb = extract_viewbox(head)
            if not vb:
                return None
            width, height = float(vb[2]), float(vb[3])
            if width <= 0 or height <= 0:
                return None
            return width, height
        except (OSError, ValueError, subprocess.TimeoutExpired):
            return None
        finally:
            temp_output.unlink(missing_ok=True)
            self._slots.release()

    def convert(
        self,
        job_dir: Path,
        settings: dict[str, Any],
        fmt: str,
        *,
        input_width: int,
        input_height: int,
        content_width: float,
        content_height: float,
        acquire_timeout: float = 5.0,
    ) -> Path:
        """Run Potrace for the requested output format, reusing cached output when present."""
        if fmt not in FORMATS:
            raise PotraceError("err.invalid_format", status=400)

        output = job_dir / f"output.{FORMATS[fmt][1]}"
        if output.exists():
            return output

        if not self.available or self.potrace_bin is None:
            raise PotraceError("err.potrace_missing", status=500)

        if not self._slots.acquire(timeout=acquire_timeout):
            raise PotraceError("err.server_busy", status=429)
        try:
            # Re-check cache after acquiring semaphore
            if output.exists():
                return output
            return self._run_locked(
                job_dir=job_dir,
                settings=settings,
                fmt=fmt,
                output=output,
                input_width=input_width,
                input_height=input_height,
                content_width=content_width,
                content_height=content_height,
            )
        finally:
            self._slots.release()

    def _run_locked(
        self,
        *,
        job_dir: Path,
        settings: dict[str, Any],
        fmt: str,
        output: Path,
        input_width: int,
        input_height: int,
        content_width: float,
        content_height: float,
    ) -> Path:
        assert self.potrace_bin is not None
        temp_output = job_dir / f".{fmt}-{uuid.uuid4().hex}.tmp"
        target_on = bool(settings.get("target_enabled")) and fmt != "dxf"

        cmd = [
            str(self.potrace_bin),
            "-b",
            fmt,
            "-o",
            str(temp_output),
            "-t",
            str(settings["turdsize"]),
            "-a",
            f'{float(settings["alphamax"]):.3f}',
            "-O",
            f'{float(settings["opttolerance"]):.3f}',
            "-C",
            str(settings["color"]),
        ]
        if settings.get("crop"):
            cmd.append("--tight")

        if target_on:
            page_w = float(settings["target_width_mm"])
            page_h = float(settings["target_height_mm"])
            cw = content_width if settings.get("crop") else float(input_width)
            ch = content_height if settings.get("crop") else float(input_height)
            if cw <= 0 or ch <= 0:
                cw, ch = float(input_width), float(input_height)

            if settings.get("target_mode") == "stretch":
                fit_w, fit_h = page_w, page_h
            else:
                scale = min(page_w / cw, page_h / ch)
                fit_w = min(cw * scale, page_w)
                fit_h = min(ch * scale, page_h)

            margin_x = max(0.0, (page_w - fit_w) / 2.0)
            margin_y = max(0.0, (page_h - fit_h) / 2.0)
            cmd.extend(
                [
                    "-W",
                    f"{fit_w:.4f}mm",
                    "-H",
                    f"{fit_h:.4f}mm",
                    "-L",
                    f"{margin_x:.4f}mm",
                    "-R",
                    f"{margin_x:.4f}mm",
                    "-T",
                    f"{margin_y:.4f}mm",
                    "-B",
                    f"{margin_y:.4f}mm",
                ]
            )
            if fmt == "ps":
                cmd.extend(["-P", f"{page_w:.4f}mmx{page_h:.4f}mm"])

        if fmt == "svg":
            cmd.append("--group")

        cmd.extend(["--", str(job_dir / "input.pbm")])

        try:
            wrapped_cmd = _wrap_with_prlimit(
                cmd,
                cpu_seconds=self.timeout_seconds + 5,
                max_file_bytes=self.max_download_bytes + 1_048_576,
            )
            result = subprocess.run(
                wrapped_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=self.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            temp_output.unlink(missing_ok=True)
            raise PotraceError("err.vectorize_timeout", status=504) from exc
        except OSError as exc:
            temp_output.unlink(missing_ok=True)
            raise PotraceError("err.potrace_failed", detail=str(exc), status=500) from exc

        if result.returncode != 0 or not temp_output.exists():
            temp_output.unlink(missing_ok=True)
            detail = result.stderr.decode("utf-8", "replace").strip()
            raise PotraceError("err.potrace_failed", detail=detail or None, status=500)

        if temp_output.stat().st_size > self.max_download_bytes:
            temp_output.unlink(missing_ok=True)
            raise PotraceError("err.download_too_large", status=413)

        if fmt == "ps" and target_on:
            set_ps_page_size(
                temp_output,
                float(settings["target_width_mm"]),
                float(settings["target_height_mm"]),
            )

        temp_output.replace(output)
        return output

    def postprocess_svg(
        self,
        svg_path: Path,
        settings: dict[str, Any],
        *,
        input_width: int,
        input_height: int,
    ) -> tuple[int, int, int, int]:
        """Apply unit rewriting and optional white background to the Potrace SVG.

        Returns `(output_width, output_height, path_count, svg_bytes)`.
        """
        if svg_path.stat().st_size > self.max_svg_bytes:
            raise ValueError("err.svg_too_complex")

        svg_text = svg_path.read_text(encoding="utf-8")
        output_width, output_height = input_width, input_height

        vb = extract_viewbox(svg_text)
        if vb:
            output_width = max(1, round(float(vb[2])))
            output_height = max(1, round(float(vb[3])))
            if settings.get("target_enabled"):
                if settings.get("target_unit") == "px" and int(settings.get("target_dpi", 96)) == 96:
                    svg_text = svg_pixel_size(
                        svg_text,
                        float(settings["target_width_mm"]) / 25.4 * int(settings["target_dpi"]),
                        float(settings["target_height_mm"]) / 25.4 * int(settings["target_dpi"]),
                    )
                else:
                    svg_text = svg_physical_size(
                        svg_text,
                        float(settings["target_width_mm"]),
                        float(settings["target_height_mm"]),
                    )
            else:
                svg_text = svg_pixel_units(svg_text, vb[2], vb[3])

        if settings.get("white_background"):
            svg_text = inject_svg_background(svg_text)

        encoded = svg_text.encode("utf-8")
        if len(encoded) > self.max_svg_bytes:
            raise ValueError("err.svg_too_complex")

        temp_svg = svg_path.parent / f".svg-{uuid.uuid4().hex}.tmp"
        temp_svg.write_bytes(encoded)
        temp_svg.replace(svg_path)

        return output_width, output_height, svg_text.count("<path"), len(encoded)
