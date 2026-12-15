"""Vectorization engines and image preprocessing utilities."""

from vektorstudio.engines.potrace import FORMATS, PotraceEngine, PotraceError
from vektorstudio.engines.preprocessing import (
    ImageValidationError,
    PreparedImage,
    prepare_bw_bitmap,
    prepare_color_image,
)
from vektorstudio.engines.vtracer_engine import (
    VTracerEngine,
    VTracerError,
    is_vtracer_available,
)

__all__ = [
    "FORMATS",
    "ImageValidationError",
    "PotraceEngine",
    "PotraceError",
    "PreparedImage",
    "VTracerEngine",
    "VTracerError",
    "is_vtracer_available",
    "prepare_bw_bitmap",
    "prepare_color_image",
]
