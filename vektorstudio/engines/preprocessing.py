"""Safe raster image preprocessing for Potrace (B&W PBM) and VTracer (color PNG)."""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageFilter, ImageOps, UnidentifiedImageError

ALLOWED_PIL_FORMATS: tuple[str, ...] = ("PNG", "JPEG", "WEBP", "BMP", "TIFF", "GIF")


class ImageValidationError(ValueError):
    """Raised when an uploaded image fails safety or format validation."""

    def __init__(self, message_key: str, **params: Any) -> None:
        super().__init__(message_key)
        self.message_key = message_key
        self.params = params


@dataclass(frozen=True)
class PreparedImage:
    """Metadata produced after decoding and normalizing an uploaded raster image."""

    width: int
    height: int
    resized: bool
    content_width: int
    content_height: int


def _decode_and_flatten(
    data: bytes,
    *,
    max_image_pixels: int,
    max_dimension: int,
) -> tuple[Image.Image, bool]:
    """Decode bytes with decompression-bomb protection, EXIF orient, flatten alpha, and downscale."""
    Image.MAX_IMAGE_PIXELS = max_image_pixels
    max_mp = max(1, round(max_image_pixels / 1_000_000))

    try:
        with Image.open(io.BytesIO(data), formats=ALLOWED_PIL_FORMATS) as opened:
            if opened.width * opened.height > max_image_pixels:
                raise ImageValidationError("err.image_too_many_pixels", max_mp=max_mp)

            orientation = 1
            try:
                orientation = int(opened.getexif().get(274, 1))
            except Exception:
                orientation = 1

            if orientation != 1:
                image = ImageOps.exif_transpose(opened)
            else:
                image = opened
            image.load()

            has_alpha = image.mode in {"RGBA", "LA", "PA"} or "transparency" in image.info
            resized = False

            # For palette images with transparency, convert to RGBA before LANCZOS
            # downscaling so alpha indices are preserved cleanly.
            if has_alpha and image.mode in {"P", "PA"}:
                converted = image.convert("RGBA")
                if image is not opened:
                    image.close()
                image = converted

            if max(image.size) > max_dimension:
                image.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)
                resized = True

            if has_alpha:
                if image.mode != "RGBA":
                    rgba = image.convert("RGBA")
                    if image is not opened:
                        image.close()
                else:
                    rgba = image
                alpha = rgba.getchannel("A")
                rgb = Image.new("RGB", rgba.size, (255, 255, 255))
                rgb.paste(rgba, mask=alpha)
                alpha.close()
                if rgba is not opened:
                    rgba.close()
            else:
                rgb = image.convert("RGB")
                if image is not opened:
                    image.close()

            return rgb, resized
    except ImageValidationError:
        raise
    except UnidentifiedImageError as exc:
        raise ImageValidationError("err.unsupported_image") from exc
    except Image.DecompressionBombError as exc:
        raise ImageValidationError("err.image_too_many_pixels", max_mp=max_mp) from exc
    except OSError as exc:
        raise ImageValidationError("err.corrupt_image") from exc


def prepare_bw_bitmap(
    data: bytes,
    settings: dict[str, Any],
    target: Path,
    *,
    max_image_pixels: int = 40_000_000,
    max_dimension: int = 5000,
) -> PreparedImage:
    """Decode an uploaded image, flatten transparency, threshold, and write a bilevel PBM."""
    rgb, resized = _decode_and_flatten(
        data,
        max_image_pixels=max_image_pixels,
        max_dimension=max_dimension,
    )
    try:
        gray = rgb.convert("L")
    finally:
        rgb.close()

    try:
        if settings.get("invert"):
            inverted = ImageOps.invert(gray)
            gray.close()
            gray = inverted

        cutoff = round(int(settings.get("threshold", 50)) * 255 / 100)
        bitmap = gray.point(lambda px: 255 if px >= cutoff else 0, mode="1")
        width, height = gray.width, gray.height
    finally:
        gray.close()

    try:
        weight = int(settings.get("line_weight", 0))
        if weight:
            mask = bitmap.convert("L")
            try:
                morphology = ImageFilter.MinFilter(3) if weight > 0 else ImageFilter.MaxFilter(3)
                for _ in range(abs(weight)):
                    filtered = mask.filter(morphology)
                    mask.close()
                    mask = filtered
                new_bitmap = mask.point(lambda px: 255 if px >= 128 else 0, mode="1")
            finally:
                mask.close()
            bitmap.close()
            bitmap = new_bitmap

        bitmap_l = bitmap.convert("L")
        try:
            inv_l = ImageOps.invert(bitmap_l)
            try:
                black_bbox = inv_l.getbbox()
            finally:
                inv_l.close()
        finally:
            bitmap_l.close()

        content_width = black_bbox[2] - black_bbox[0] if black_bbox else 0
        content_height = black_bbox[3] - black_bbox[1] if black_bbox else 0

        bitmap.save(target)
        return PreparedImage(
            width=width,
            height=height,
            resized=resized,
            content_width=content_width,
            content_height=content_height,
        )
    finally:
        bitmap.close()


def prepare_color_image(
    data: bytes,
    target: Path,
    *,
    max_image_pixels: int = 40_000_000,
    max_dimension: int = 5000,
) -> PreparedImage:
    """Decode an uploaded image, flatten transparency onto white, and write RGB PNG."""
    rgb, resized = _decode_and_flatten(
        data,
        max_image_pixels=max_image_pixels,
        max_dimension=max_dimension,
    )
    try:
        width, height = rgb.width, rgb.height
        rgb.save(target, format="PNG")
    finally:
        rgb.close()
    return PreparedImage(
        width=width,
        height=height,
        resized=resized,
        content_width=width,
        content_height=height,
    )
