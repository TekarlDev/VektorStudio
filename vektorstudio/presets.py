"""Curated vectorization presets and quick physical page sizes for VektorStudio."""

from __future__ import annotations

from typing import Any

PRESETS: list[dict[str, Any]] = [
    {
        "id": "logo_sharp",
        "mode": "bw",
        "label_key": "preset.logo_sharp.label",
        "desc_key": "preset.logo_sharp.desc",
        "settings": {
            "turdsize": 2,
            "corners": 20,
            "optimize": 20,
            "line_weight": 0,
            "crop": False,
            "invert": False,
        },
    },
    {
        "id": "sketch_drawing",
        "mode": "bw",
        "label_key": "preset.sketch_drawing.label",
        "desc_key": "preset.sketch_drawing.desc",
        "settings": {
            "turdsize": 4,
            "corners": 85,
            "optimize": 35,
            "line_weight": 0,
            "crop": False,
            "invert": False,
        },
    },
    {
        "id": "laser_stamp",
        "mode": "bw",
        "label_key": "preset.laser_stamp.label",
        "desc_key": "preset.laser_stamp.desc",
        "settings": {
            "turdsize": 6,
            "corners": 45,
            "optimize": 25,
            "line_weight": 1,
            "crop": True,
            "invert": False,
        },
    },
    {
        "id": "technical_cad",
        "mode": "bw",
        "label_key": "preset.technical_cad.label",
        "desc_key": "preset.technical_cad.desc",
        "settings": {
            "turdsize": 1,
            "corners": 10,
            "optimize": 10,
            "line_weight": 0,
            "crop": False,
            "invert": False,
        },
    },
    {
        "id": "color_logo",
        "mode": "color",
        "label_key": "preset.color_logo.label",
        "desc_key": "preset.color_logo.desc",
        "settings": {
            "colormode": "color",
            "hierarchical": "stacked",
            "trace_mode": "spline",
            "filter_speckle": 4,
            "color_precision": 6,
            "layer_difference": 16,
            "corner_threshold": 45,
            "splice_threshold": 45,
            "path_precision": 3,
        },
    },
    {
        "id": "color_illustration",
        "mode": "color",
        "label_key": "preset.color_illustration.label",
        "desc_key": "preset.color_illustration.desc",
        "settings": {
            "colormode": "color",
            "hierarchical": "stacked",
            "trace_mode": "spline",
            "filter_speckle": 6,
            "color_precision": 7,
            "layer_difference": 12,
            "corner_threshold": 65,
            "splice_threshold": 45,
            "path_precision": 3,
        },
    },
]

PAGE_SIZES: list[dict[str, Any]] = [
    {
        "id": "a4",
        "label": "A4",
        "width": 210.0,
        "height": 297.0,
        "unit": "mm",
    },
    {
        "id": "a5",
        "label": "A5",
        "width": 148.0,
        "height": 210.0,
        "unit": "mm",
    },
    {
        "id": "a6",
        "label": "A6",
        "width": 105.0,
        "height": 148.0,
        "unit": "mm",
    },
    {
        "id": "us_letter",
        "label": "US Letter",
        "width": 215.9,
        "height": 279.4,
        "unit": "mm",
    },
    {
        "id": "sticker_50",
        "label": "Sticker 50×50 mm",
        "width": 50.0,
        "height": 50.0,
        "unit": "mm",
    },
    {
        "id": "badge_100",
        "label": "Badge 100×100 mm",
        "width": 100.0,
        "height": 100.0,
        "unit": "mm",
    },
]
