"""VTracer color vectorization engine (isolated subprocess with rlimits & SVG postprocessing)."""

from __future__ import annotations

import importlib
import importlib.util
import json
import subprocess
import sys
import threading
import uuid
from pathlib import Path
from typing import Any

from vektorstudio.engines.svg_utils import (
    ensure_viewbox,
    extract_viewbox,
    inject_svg_background,
    svg_physical_size,
    svg_pixel_size,
    svg_set_preserve_aspect_ratio,
    svg_set_size,
    svg_set_viewbox,
)


class VTracerError(RuntimeError):
    """Raised when VTracer execution fails, times out, or is unavailable."""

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


def _import_vtracer() -> Any:
    """Import and return the vtracer module (hookable for unit tests)."""
    return importlib.import_module("vtracer")


def is_vtracer_available() -> bool:
    """Return True if the `vtracer` package is importable without importing it eagerly."""
    return importlib.util.find_spec("vtracer") is not None


class VTracerEngine:
    """Thread-safe wrapper around VTracer with subprocess isolation and bounded concurrency."""

    def __init__(
        self,
        *,
        concurrency: int = 2,
        timeout_seconds: int = 120,
        max_svg_bytes: int = 50 * 1024 * 1024,
    ) -> None:
        self.timeout_seconds = timeout_seconds
        self.max_svg_bytes = max_svg_bytes
        self._slots = threading.BoundedSemaphore(max(1, concurrency))

    @property
    def available(self) -> bool:
        return is_vtracer_available()

    def _run_vtracer_subprocess(
        self,
        input_path: Path,
        output_path: Path,
        params: dict[str, Any],
    ) -> None:
        cmd = [
            sys.executable,
            "-m",
            "vektorstudio.engines._vtracer_worker",
            "--cpu-limit",
            str(self.timeout_seconds + 5),
            "--fsize-limit",
            str(self.max_svg_bytes + 1_048_576),
            "--",
            str(input_path),
            str(output_path),
            json.dumps(params, separators=(",", ":")),
        ]
        try:
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=self.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise VTracerError("err.vectorize_timeout", status=504) from exc
        except OSError as exc:
            raise VTracerError("err.vtracer_failed", detail=str(exc), status=500) from exc

        if result.returncode != 0:
            detail = result.stderr.decode("utf-8", "replace").strip()
            if result.returncode == 3:
                raise VTracerError("err.vtracer_missing", detail=detail or None, status=501)
            raise VTracerError("err.vtracer_failed", detail=detail or None, status=500)

    def vectorize(
        self,
        input_path: Path,
        output_path: Path,
        settings: dict[str, Any],
        *,
        input_width: int,
        input_height: int,
    ) -> tuple[int, int, int, int]:
        """Trace an RGB PNG into a color SVG and apply postprocessing.

        Returns `(output_width, output_height, path_count, svg_bytes)`.
        """
        try:
            mod = _import_vtracer()
        except ImportError as exc:
            raise VTracerError("err.vtracer_missing", status=501) from exc

        if not self._slots.acquire(timeout=5.0):
            raise VTracerError("err.server_busy", status=429)

        temp_output = output_path.parent / f".vtracer-{uuid.uuid4().hex}.svg"
        params = {
            "colormode": str(settings.get("colormode", "color")),
            "hierarchical": str(settings.get("hierarchical", "stacked")),
            "mode": str(settings.get("trace_mode", "spline")),
            "filter_speckle": int(settings.get("filter_speckle", 4)),
            "color_precision": int(settings.get("color_precision", 6)),
            "layer_difference": int(settings.get("layer_difference", 16)),
            "corner_threshold": int(settings.get("corner_threshold", 60)),
            "length_threshold": float(settings.get("length_threshold", 4.0)),
            "splice_threshold": int(settings.get("splice_threshold", 45)),
            "path_precision": int(settings.get("path_precision", 3)),
        }

        try:
            # Isolate real vtracer native extension in a subprocess with timeout + rlimits;
            # allow in-memory mocks in unit tests (which lack __file__) to run directly.
            if getattr(mod, "__file__", None):
                self._run_vtracer_subprocess(input_path, temp_output, params)
            else:
                mod.convert_image_to_svg_py(
                    str(input_path),
                    str(temp_output),
                    **params,
                )

            if not temp_output.exists():
                raise VTracerError("err.vtracer_failed", status=500)

            if temp_output.stat().st_size > self.max_svg_bytes:
                raise ValueError("err.svg_too_complex")

            svg_text = temp_output.read_text(encoding="utf-8")
            svg_text = ensure_viewbox(svg_text, input_width, input_height)

            vb = extract_viewbox(svg_text)
            output_width = max(1, round(float(vb[2]))) if vb else input_width
            output_height = max(1, round(float(vb[3]))) if vb else input_height

            if settings.get("target_enabled"):
                target_w_mm = float(settings["target_width_mm"])
                target_h_mm = float(settings["target_height_mm"])
                if settings.get("target_unit") == "px" and int(settings.get("target_dpi", 96)) == 96:
                    svg_text = svg_pixel_size(
                        svg_text,
                        target_w_mm / 25.4 * int(settings["target_dpi"]),
                        target_h_mm / 25.4 * int(settings["target_dpi"]),
                    )
                else:
                    svg_text = svg_physical_size(
                        svg_text,
                        target_w_mm,
                        target_h_mm,
                    )
                target_mode = settings.get("target_mode", "fit")
                par = "none" if target_mode == "stretch" else "xMidYMid meet"
                svg_text = svg_set_preserve_aspect_ratio(svg_text, par)

                # When fitting with white background, expand & center viewBox to match
                # the target aspect ratio so letterboxed margins are filled white.
                if (
                    target_mode == "fit"
                    and settings.get("white_background")
                    and vb is not None
                    and target_w_mm > 0
                    and target_h_mm > 0
                ):
                    vx, vy, vw, vh = (float(vb[0]), float(vb[1]), float(vb[2]), float(vb[3]))
                    if vw > 0 and vh > 0:
                        target_aspect = target_w_mm / target_h_mm
                        vb_aspect = vw / vh
                        if target_aspect > vb_aspect:
                            new_vw = vh * target_aspect
                            new_vx = vx - (new_vw - vw) / 2.0
                            svg_text = svg_set_viewbox(svg_text, new_vx, vy, new_vw, vh)
                        elif target_aspect < vb_aspect:
                            new_vh = vw / target_aspect
                            new_vy = vy - (new_vh - vh) / 2.0
                            svg_text = svg_set_viewbox(svg_text, vx, new_vy, vw, new_vh)
            else:
                svg_text = svg_set_size(svg_text, str(output_width), str(output_height))

            if settings.get("white_background"):
                svg_text = inject_svg_background(svg_text)

            encoded = svg_text.encode("utf-8")
            if len(encoded) > self.max_svg_bytes:
                raise ValueError("err.svg_too_complex")

            final_tmp = output_path.parent / f".svg-{uuid.uuid4().hex}.tmp"
            final_tmp.write_bytes(encoded)
            final_tmp.replace(output_path)

            return output_width, output_height, svg_text.count("<path"), len(encoded)
        except (ValueError, VTracerError):
            raise
        except Exception as exc:
            raise VTracerError("err.vtracer_failed", detail=str(exc), status=500) from exc
        finally:
            temp_output.unlink(missing_ok=True)
            self._slots.release()

    # Alias for callers expecting convert()
    convert = vectorize
