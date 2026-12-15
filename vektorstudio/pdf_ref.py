"""Safe PDF page-size extraction using poppler-utils (pdfinfo)."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any

MAX_PDFINFO_STDOUT_BYTES = 65536


class PdfReferenceError(ValueError):
    """Raised when a PDF size reference cannot be inspected."""

    def __init__(self, message_key: str, *, status: int = 400, **params: Any) -> None:
        super().__init__(message_key)
        self.message_key = message_key
        self.status = status
        self.params = params


@dataclass(frozen=True)
class PdfPageSize:
    """First-page physical dimensions of a reference PDF."""

    width_pt: float
    height_pt: float
    width_mm: float
    height_mm: float
    pages: int | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "width_pt": round(self.width_pt, 3),
            "height_pt": round(self.height_pt, 3),
            "width_mm": round(self.width_mm, 2),
            "height_mm": round(self.height_mm, 2),
            "pages": self.pages,
        }


def is_pdfinfo_available() -> bool:
    return shutil.which("pdfinfo") is not None


def inspect_pdf_size(
    data: bytes,
    *,
    max_bytes: int = 25 * 1024 * 1024,
    timeout_seconds: int = 20,
    tmp_dir: Path | None = None,
) -> PdfPageSize:
    """Validate PDF bytes and extract first-page dimensions via `pdfinfo`."""
    pdfinfo = shutil.which("pdfinfo")
    if not pdfinfo:
        raise PdfReferenceError("err.pdfinfo_missing", status=501)

    if not data:
        raise PdfReferenceError("err.empty_pdf", status=400)

    if len(data) > max_bytes:
        max_mb = max(1, round(max_bytes / (1024 * 1024)))
        raise PdfReferenceError("err.pdf_too_large", status=413, max_mb=max_mb)

    if not data.startswith(b"%PDF-"):
        raise PdfReferenceError("err.invalid_pdf", status=400)

    if tmp_dir is not None:
        tmp_dir.mkdir(mode=0o700, parents=True, exist_ok=True)

    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix="vektorstudio-ref-",
            suffix=".pdf",
            dir=str(tmp_dir) if tmp_dir is not None else None,
            delete=False,
        ) as handle:
            handle.write(data)
            tmp_path = Path(handle.name)

        cmd = [pdfinfo, "--", str(tmp_path)]
        prlimit = shutil.which("prlimit")
        if prlimit:
            cmd = [prlimit, f"--cpu={timeout_seconds}", "--", *cmd]

        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        timed_out = False

        def _kill_on_timeout() -> None:
            nonlocal timed_out
            timed_out = True
            try:
                proc.kill()
            except OSError:
                pass

        timer = threading.Timer(timeout_seconds, _kill_on_timeout)
        timer.daemon = True
        timer.start()
        try:
            assert proc.stdout is not None
            raw_stdout = proc.stdout.read(MAX_PDFINFO_STDOUT_BYTES)
            proc.stdout.close()
            if proc.poll() is None:
                try:
                    proc.wait(timeout=max(1, timeout_seconds))
                except subprocess.TimeoutExpired:
                    timed_out = True
                    proc.kill()
                    proc.wait()
        finally:
            timer.cancel()

        if timed_out:
            raise PdfReferenceError("err.pdf_timeout", status=504)

        if proc.returncode != 0:
            raise PdfReferenceError("err.pdf_unreadable", status=400)

        text = raw_stdout.decode("utf-8", "replace")
        match = re.search(r"Page size:\s+(\d+(?:\.\d+)?)\s+x\s+(\d+(?:\.\d+)?)\s+pts", text)
        if not match:
            raise PdfReferenceError("err.pdf_no_size", status=400)

        width_pt, height_pt = float(match.group(1)), float(match.group(2))
        rot_match = re.search(r"Page rot:\s+(\d+)", text)
        if rot_match and int(rot_match.group(1)) % 180 == 90:
            width_pt, height_pt = height_pt, width_pt

        width_mm = width_pt / 72.0 * 25.4
        height_mm = height_pt / 72.0 * 25.4
        if width_mm <= 0.0 or height_mm <= 0.0:
            raise PdfReferenceError("err.pdf_no_size", status=400)
        if width_mm > 2000.0 or height_mm > 2000.0:
            raise PdfReferenceError("err.pdf_page_too_large", status=400)

        pages_match = re.search(r"Pages:\s+(\d+)", text)
        pages = int(pages_match.group(1)) if pages_match else None

        return PdfPageSize(
            width_pt=width_pt,
            height_pt=height_pt,
            width_mm=width_mm,
            height_mm=height_mm,
            pages=pages,
        )
    except subprocess.TimeoutExpired as exc:
        raise PdfReferenceError("err.pdf_timeout", status=504) from exc
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
