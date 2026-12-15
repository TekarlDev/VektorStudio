"""Fast, regex-based SVG postprocessing utilities shared by vectorization engines."""

from __future__ import annotations

import re

VIEWBOX_RE = re.compile(
    r'viewBox="([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)"'
)
SVG_OPEN_TAG_RE = re.compile(r"<svg\b[^>]*>", flags=re.DOTALL)


def extract_viewbox(svg: str) -> tuple[str, str, str, str] | None:
    """Return `(x, y, width, height)` strings from the SVG viewBox attribute, if present."""
    match = VIEWBOX_RE.search(svg)
    if not match:
        return None
    return match.group(1), match.group(2), match.group(3), match.group(4)


def ensure_viewbox(svg: str, width: int, height: int) -> str:
    """Ensure the root `<svg>` element has a `viewBox` attribute."""
    if VIEWBOX_RE.search(svg):
        return svg

    def _add_vb(match: re.Match[str]) -> str:
        tag = match.group(0)
        return f'{tag[:-1]} viewBox="0 0 {width} {height}">'

    return SVG_OPEN_TAG_RE.sub(_add_vb, svg, count=1)


def svg_set_viewbox(svg: str, x: float, y: float, width: float, height: float) -> str:
    """Replace or add the `viewBox` attribute on the root `<svg>` element."""
    vb_attr = f'viewBox="{x:.4f} {y:.4f} {width:.4f} {height:.4f}"'
    if VIEWBOX_RE.search(svg):
        return VIEWBOX_RE.sub(vb_attr, svg, count=1)
    return SVG_OPEN_TAG_RE.sub(
        lambda m: f"{m.group(0)[:-1]} {vb_attr}>",
        svg,
        count=1,
    )


def inject_svg_background(svg: str) -> str:
    """Insert an opaque white `<rect>` behind all paths in an SVG."""
    vb = extract_viewbox(svg)
    if vb:
        x, y, w, h = vb
        rect = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#ffffff"/>'
    else:
        rect = '<rect x="0" y="0" width="100%" height="100%" fill="#ffffff"/>'
    return SVG_OPEN_TAG_RE.sub(lambda m: m.group(0) + rect, svg, count=1)


def svg_pixel_units(svg: str, width: str, height: str) -> str:
    """Convert Potrace's `pt` root dimensions to CSS pixel dimensions matching viewBox."""
    svg = re.sub(
        r'(<svg\b[^>]*?)\bwidth="[-+0-9.eE]+pt"',
        lambda m: f'{m.group(1)}width="{width}"',
        svg,
        count=1,
        flags=re.DOTALL,
    )
    return re.sub(
        r'(<svg\b[^>]*?)\bheight="[-+0-9.eE]+pt"',
        lambda m: f'{m.group(1)}height="{height}"',
        svg,
        count=1,
        flags=re.DOTALL,
    )


def svg_set_size(svg: str, width: str, height: str) -> str:
    """Set or replace `width` and `height` attributes on the root `<svg>` tag."""
    if re.search(r'<svg\b[^>]*?\bwidth="[^"]*"', svg, flags=re.DOTALL):
        svg = re.sub(
            r'(<svg\b[^>]*?)\bwidth="[^"]*"',
            lambda m: f'{m.group(1)}width="{width}"',
            svg,
            count=1,
            flags=re.DOTALL,
        )
    else:
        svg = SVG_OPEN_TAG_RE.sub(
            lambda m: f'{m.group(0)[:-1]} width="{width}">',
            svg,
            count=1,
        )

    if re.search(r'<svg\b[^>]*?\bheight="[^"]*"', svg, flags=re.DOTALL):
        svg = re.sub(
            r'(<svg\b[^>]*?)\bheight="[^"]*"',
            lambda m: f'{m.group(1)}height="{height}"',
            svg,
            count=1,
            flags=re.DOTALL,
        )
    else:
        svg = SVG_OPEN_TAG_RE.sub(
            lambda m: f'{m.group(0)[:-1]} height="{height}">',
            svg,
            count=1,
        )
    return svg


def svg_physical_size(svg: str, width_mm: float, height_mm: float) -> str:
    """Override the SVG root size with physical millimeter dimensions."""
    return svg_set_size(svg, f"{width_mm:.4f}mm", f"{height_mm:.4f}mm")


def svg_pixel_size(svg: str, width_px: float, height_px: float) -> str:
    """Override the SVG root size with CSS pixel dimensions."""
    return svg_set_size(svg, f"{width_px:.4f}px", f"{height_px:.4f}px")


def svg_set_preserve_aspect_ratio(svg: str, value: str) -> str:
    """Set or replace `preserveAspectRatio` on the root `<svg>` element."""
    if re.search(r'<svg\b[^>]*?\bpreserveAspectRatio="[^"]*"', svg, flags=re.DOTALL):
        return re.sub(
            r'(<svg\b[^>]*?)\bpreserveAspectRatio="[^"]*"',
            lambda m: f'{m.group(1)}preserveAspectRatio="{value}"',
            svg,
            count=1,
            flags=re.DOTALL,
        )
    return SVG_OPEN_TAG_RE.sub(
        lambda m: f'{m.group(0)[:-1]} preserveAspectRatio="{value}">',
        svg,
        count=1,
    )
