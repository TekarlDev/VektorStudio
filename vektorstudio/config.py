"""Application configuration for VektorStudio."""

from __future__ import annotations

import os
import shutil
import stat
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_REPO_URL = "https://github.com/TekarlDev/VektorStudio"
DEFAULT_AUTHOR_NAME = "tech-karl.dev"
DEFAULT_AUTHOR_URL = "https://tech-karl.dev"
DEFAULT_CONTACT_URL = "https://tech-karl.dev"


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(
    value: str | None,
    default: int,
    *,
    low: int | None = None,
    high: int | None = None,
) -> int:
    if value is None or value.strip() == "":
        parsed = default
    else:
        try:
            parsed = int(value.strip())
        except ValueError:
            parsed = default
    if low is not None:
        parsed = max(low, parsed)
    if high is not None:
        parsed = min(high, parsed)
    return parsed


def _sanitize_url(url: str | None, default: str = "") -> str:
    raw = (url or "").strip()
    if not raw:
        return default
    parsed = urlparse(raw)
    if parsed.scheme in {"http", "https", "mailto"}:
        return raw
    return default


def create_default_job_root() -> Path:
    """Create a private, per-user job directory (mode 0700).

    Avoids trusting a predictable world-writable path under /tmp that another
    local user could pre-create or symlink.
    """
    uid = os.getuid() if hasattr(os, "getuid") else 0
    root = Path(tempfile.gettempdir()) / f"vektorstudio-jobs-{uid}"
    try:
        root.mkdir(mode=0o700, exist_ok=True)
        info = root.lstat()
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            raise RuntimeError("Unsafe job directory")
        if hasattr(os, "getuid") and info.st_uid != uid:
            raise RuntimeError("Job directory has unexpected owner")
        os.chmod(root, 0o700)
        return root
    except (OSError, RuntimeError):
        return Path(tempfile.mkdtemp(prefix="vektorstudio-jobs-"))


def discover_potrace_bin(
    env: Mapping[str, str] | None = None,
    base_dir: Path = BASE_DIR,
) -> Path | None:
    """Locate the Potrace binary in order of precedence:
    1. POTRACE_BIN environment variable
    2. <BASE_DIR>/vendor/potrace/bin/potrace
    3. System PATH via shutil.which("potrace")
    """
    environ = env if env is not None else os.environ
    explicit = (environ.get("POTRACE_BIN") or "").strip()
    if explicit:
        candidate = Path(explicit)
        return candidate if candidate.is_file() else None

    vendored = base_dir / "vendor" / "potrace" / "bin" / "potrace"
    if vendored.is_file() and os.access(vendored, os.X_OK):
        return vendored

    system_bin = shutil.which("potrace")
    if system_bin:
        return Path(system_bin)

    return None


@dataclass(frozen=True)
class Config:
    """Immutable runtime configuration for VektorStudio."""

    host: str = "127.0.0.1"
    port: int = 8000
    debug: bool = False
    public_demo_mode: bool = False

    max_upload_bytes: int = 25 * 1024 * 1024
    pdf_ref_max_bytes: int = 25 * 1024 * 1024
    max_image_pixels: int = 40_000_000
    max_dimension: int = 5000
    max_svg_bytes: int = 50 * 1024 * 1024
    max_download_bytes: int = 100 * 1024 * 1024
    max_batch_items: int = 20
    max_batch_total_bytes: int = 100 * 1024 * 1024
    max_batch_uncompressed_bytes: int = 300 * 1024 * 1024

    job_ttl_seconds: int = 1800
    max_jobs: int = 100
    max_job_root_bytes: int = 2048 * 1024 * 1024

    rate_limit_enabled: bool = True
    rate_limit_vectorize_per_min: int = 120
    rate_limit_batch_per_min: int = 30
    rate_limit_pdf_per_min: int = 60
    rate_limit_download_per_min: int = 240
    rate_limit_delete_per_min: int = 240

    trusted_proxies: int = 0
    job_root: Path = field(default_factory=create_default_job_root)
    potrace_bin: Path | None = field(default_factory=discover_potrace_bin)
    concurrency: int = 2

    repo_url: str = DEFAULT_REPO_URL
    sponsor_url: str = ""
    contact_url: str = ""
    author_name: str = ""
    author_url: str = ""

    @property
    def potrace_available(self) -> bool:
        return self.potrace_bin is not None and self.potrace_bin.is_file()

    @property
    def footer_links(self) -> dict[str, str]:
        return {
            "repo_url": self.repo_url,
            "sponsor_url": self.sponsor_url,
            "contact_url": self.contact_url,
            "author_name": self.author_name,
            "author_url": self.author_url,
        }

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Config:
        environ = env if env is not None else os.environ
        demo = _parse_bool(environ.get("PUBLIC_DEMO_MODE"), False)

        default_upload_mb = 15 if demo else 25
        default_image_pixels = 20_000_000 if demo else 40_000_000
        default_dimension = 3500 if demo else 5000
        default_batch_items = 10 if demo else 20
        default_batch_total_mb = 50 if demo else 100
        default_batch_uncompressed_mb = 150 if demo else 300
        default_job_ttl = 900 if demo else 1800
        default_max_jobs = 60 if demo else 100
        default_max_job_root_mb = 512 if demo else 2048
        default_rl_vec = 30 if demo else 120
        default_rl_batch = 10 if demo else 30
        default_rl_pdf = 20 if demo else 60
        default_rl_download = 60 if demo else 240
        default_rl_delete = 60 if demo else 240

        max_upload_mb = _parse_int(
            environ.get("VEKTORSTUDIO_MAX_UPLOAD_MB"),
            default_upload_mb,
            low=1,
            high=200,
        )
        max_upload_bytes = max_upload_mb * 1024 * 1024

        max_batch_total_mb = _parse_int(
            environ.get("VEKTORSTUDIO_MAX_BATCH_TOTAL_MB"),
            default_batch_total_mb,
            low=5,
            high=1024,
        )
        max_batch_total_bytes = max_batch_total_mb * 1024 * 1024

        max_job_root_mb = _parse_int(
            environ.get("VEKTORSTUDIO_MAX_JOB_ROOT_MB"),
            default_max_job_root_mb,
            low=32,
            high=65536,
        )

        job_root_env = (environ.get("VEKTORSTUDIO_JOB_ROOT") or "").strip()
        if job_root_env:
            job_root = Path(job_root_env).expanduser().resolve()
            job_root.mkdir(mode=0o700, parents=True, exist_ok=True)
            try:
                os.chmod(job_root, 0o700)
            except OSError:
                pass
        else:
            job_root = create_default_job_root()

        return cls(
            host=(environ.get("HOST") or "127.0.0.1").strip() or "127.0.0.1",
            port=_parse_int(environ.get("PORT"), 8000, low=1, high=65535),
            debug=_parse_bool(environ.get("FLASK_DEBUG"), False),
            public_demo_mode=demo,
            max_upload_bytes=max_upload_bytes,
            pdf_ref_max_bytes=max_upload_bytes,
            max_image_pixels=_parse_int(
                environ.get("VEKTORSTUDIO_MAX_IMAGE_PIXELS"),
                default_image_pixels,
                low=1_000_000,
                high=100_000_000,
            ),
            max_dimension=_parse_int(
                environ.get("VEKTORSTUDIO_MAX_DIMENSION"),
                default_dimension,
                low=500,
                high=10000,
            ),
            max_batch_items=_parse_int(
                environ.get("VEKTORSTUDIO_MAX_BATCH_ITEMS"),
                default_batch_items,
                low=1,
                high=100,
            ),
            max_batch_total_bytes=max_batch_total_bytes,
            max_batch_uncompressed_bytes=default_batch_uncompressed_mb * 1024 * 1024,
            job_ttl_seconds=_parse_int(
                environ.get("VEKTORSTUDIO_JOB_TTL_SECONDS"),
                default_job_ttl,
                low=60,
                high=86400,
            ),
            max_jobs=_parse_int(
                environ.get("VEKTORSTUDIO_MAX_JOBS"),
                default_max_jobs,
                low=5,
                high=10000,
            ),
            max_job_root_bytes=max_job_root_mb * 1024 * 1024,
            rate_limit_enabled=_parse_bool(
                environ.get("VEKTORSTUDIO_RATE_LIMIT_ENABLED"),
                True,
            ),
            rate_limit_vectorize_per_min=_parse_int(
                environ.get("VEKTORSTUDIO_RATE_LIMIT_VECTORIZE_PER_MIN"),
                default_rl_vec,
                low=1,
                high=10000,
            ),
            rate_limit_batch_per_min=_parse_int(
                environ.get("VEKTORSTUDIO_RATE_LIMIT_BATCH_PER_MIN"),
                default_rl_batch,
                low=1,
                high=10000,
            ),
            rate_limit_pdf_per_min=_parse_int(
                environ.get("VEKTORSTUDIO_RATE_LIMIT_PDF_PER_MIN"),
                default_rl_pdf,
                low=1,
                high=10000,
            ),
            rate_limit_download_per_min=_parse_int(
                environ.get("VEKTORSTUDIO_RATE_LIMIT_DOWNLOAD_PER_MIN"),
                default_rl_download,
                low=1,
                high=10000,
            ),
            rate_limit_delete_per_min=_parse_int(
                environ.get("VEKTORSTUDIO_RATE_LIMIT_DELETE_PER_MIN"),
                default_rl_delete,
                low=1,
                high=10000,
            ),
            trusted_proxies=_parse_int(
                environ.get("VEKTORSTUDIO_TRUSTED_PROXIES"),
                0,
                low=0,
                high=10,
            ),
            job_root=job_root,
            potrace_bin=discover_potrace_bin(environ),
            concurrency=_parse_int(
                environ.get("VEKTORSTUDIO_CONCURRENCY"),
                2,
                low=1,
                high=16,
            ),
            repo_url=_sanitize_url(
                environ.get("VEKTORSTUDIO_REPO_URL"),
                DEFAULT_REPO_URL,
            ),
            sponsor_url=_sanitize_url(environ.get("VEKTORSTUDIO_SPONSOR_URL"), ""),
            contact_url=_sanitize_url(environ.get("VEKTORSTUDIO_CONTACT_URL"), DEFAULT_CONTACT_URL),
            author_name=(environ.get("VEKTORSTUDIO_AUTHOR_NAME") or DEFAULT_AUTHOR_NAME).strip()[:120],
            author_url=_sanitize_url(environ.get("VEKTORSTUDIO_AUTHOR_URL"), DEFAULT_AUTHOR_URL),
        )
