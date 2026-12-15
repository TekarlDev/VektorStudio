"""Lightweight EN/DE internationalization for VektorStudio server responses and UI."""

from __future__ import annotations

from typing import Any

from flask import Request

SUPPORTED_LANGS: tuple[str, ...] = ("en", "de")
DEFAULT_LANG = "en"

TRANSLATIONS: dict[str, dict[str, str]] = {
    "en": {
        # Errors
        "err.invalid_origin": "Invalid request origin.",
        "err.rate_limited": "Too many requests. Please wait {seconds} seconds.",
        "err.server_busy": "The server is currently busy. Please wait a moment.",
        "err.potrace_missing": "Potrace is not installed. Please run scripts/build-potrace.sh first.",
        "err.vtracer_missing": "Color mode requires the vtracer package to be installed.",
        "err.invalid_mode": "Invalid vectorization mode. Expected 'bw' or 'color'.",
        "err.no_file": "No file uploaded.",
        "err.empty_file": "The uploaded file is empty.",
        "err.file_too_large": "The file exceeds the maximum size of {max_mb} MB.",
        "err.image_too_many_pixels": "The image is too large (maximum {max_mp} megapixels). Please resize it first.",
        "err.unsupported_image": "Unsupported file format. Please use PNG, JPG, WebP, BMP, TIFF, or GIF.",
        "err.corrupt_image": "The image file could not be read. Is it corrupted?",
        "err.svg_too_complex": "The vectorized output is too complex. Please reduce detail or adjust thresholds.",
        "err.vectorize_timeout": "Vectorization took too long and timed out.",
        "err.potrace_failed": "Potrace could not process the file.",
        "err.vtracer_failed": "Color vectorization failed.",
        "err.vectorize_unexpected": "An unexpected error occurred during vectorization.",
        "err.download_too_large": "The output file is too large. Please reduce detail.",
        "err.format_unsupported_for_mode": "Format '{fmt}' is not supported for '{mode}' jobs.",
        "err.invalid_json": "Invalid request. Expected a JSON object.",
        "err.invalid_format": "Invalid output format.",
        "err.invalid_batch_ids": "Please provide 1 to {max_items} unique job IDs.",
        "err.jobs_missing_or_expired": "Unknown or expired jobs: {ids}",
        "err.batch_format_mismatch": "Format '{fmt}' is not supported by all selected jobs (color jobs support SVG only).",
        "err.zip_too_large": "The ZIP archive is too large. Please select fewer or smaller files.",
        "err.batch_timeout": "Batch export timed out. Please select fewer or smaller files.",
        "err.batch_unexpected": "An unexpected error occurred while creating the ZIP archive.",
        "err.pdfinfo_missing": "PDF size references require poppler-utils (pdfinfo) on the server.",
        "err.no_pdf": "No PDF file uploaded.",
        "err.empty_pdf": "The PDF file is empty.",
        "err.pdf_too_large": "The PDF file exceeds the maximum size of {max_mb} MB.",
        "err.invalid_pdf": "Please choose a valid PDF file as a size reference.",
        "err.pdf_unreadable": "The PDF file could not be read.",
        "err.pdf_no_size": "Could not determine the page size of the PDF file.",
        "err.pdf_page_too_large": "The PDF page exceeds 2000 mm. Please choose a smaller reference.",
        "err.pdf_timeout": "Inspecting the PDF took too long.",
        # Presets
        "preset.logo_sharp.label": "Logo Sharp",
        "preset.logo_sharp.desc": "Crisp corners and clean edges for logos and icons.",
        "preset.sketch_drawing.label": "Sketch / Drawing",
        "preset.sketch_drawing.desc": "Smooth organic curves for hand-drawn artwork.",
        "preset.laser_stamp.label": "Laser / Stamp",
        "preset.laser_stamp.desc": "Slightly bolder strokes, speckle filtering, and tight crop.",
        "preset.technical_cad.label": "Technical / CAD",
        "preset.technical_cad.desc": "Maximum geometric fidelity with minimal smoothing.",
        "preset.color_logo.label": "Color Logo",
        "preset.color_logo.desc": "Clean stacked color shapes for logos and flat graphics.",
        "preset.color_illustration.label": "Color Illustration",
        "preset.color_illustration.desc": "Higher color precision and smoother curves for illustrations.",
    },
    "de": {
        # Errors
        "err.invalid_origin": "Ungültige Anfrage-Herkunft.",
        "err.rate_limited": "Zu viele Anfragen. Bitte {seconds} Sekunden warten.",
        "err.server_busy": "Der Server ist gerade ausgelastet. Bitte kurz warten.",
        "err.potrace_missing": "Potrace ist nicht installiert. Bitte zuerst scripts/build-potrace.sh ausführen.",
        "err.vtracer_missing": "Der Farbmodus benötigt das Python-Paket vtracer.",
        "err.invalid_mode": "Ungültiger Vektorisierungsmodus. Erwartet wird 'bw' oder 'color'.",
        "err.no_file": "Keine Datei übermittelt.",
        "err.empty_file": "Die Datei ist leer.",
        "err.file_too_large": "Die Datei ist größer als {max_mb} MB.",
        "err.image_too_many_pixels": "Das Bild ist zu groß (maximal {max_mp} Megapixel). Bitte vorher verkleinern.",
        "err.unsupported_image": "Dieses Dateiformat wird nicht erkannt. Bitte PNG, JPG, WebP, BMP, TIFF oder GIF verwenden.",
        "err.corrupt_image": "Die Bilddatei konnte nicht gelesen werden. Ist sie beschädigt?",
        "err.svg_too_complex": "Das Ergebnis ist zu komplex. Bitte Schwellwert oder Details reduzieren.",
        "err.vectorize_timeout": "Die Vektorisierung hat zu lange gedauert.",
        "err.potrace_failed": "Potrace konnte die Datei nicht verarbeiten.",
        "err.vtracer_failed": "Die Farb-Vektorisierung ist fehlgeschlagen.",
        "err.vectorize_unexpected": "Beim Vektorisieren ist ein unerwarteter Fehler aufgetreten.",
        "err.download_too_large": "Die Ausgabedatei ist zu groß. Bitte Details reduzieren.",
        "err.format_unsupported_for_mode": "Das Format '{fmt}' wird für den Modus '{mode}' nicht unterstützt.",
        "err.invalid_json": "Ungültige Anfrage. Erwartet wird ein JSON-Objekt.",
        "err.invalid_format": "Ungültiges Ausgabeformat.",
        "err.invalid_batch_ids": "Bitte 1 bis {max_items} eindeutige Job-IDs angeben.",
        "err.jobs_missing_or_expired": "Unbekannte oder abgelaufene Jobs: {ids}",
        "err.batch_format_mismatch": "Das Format '{fmt}' wird nicht von allen gewählten Jobs unterstützt (Farb-Jobs unterstützen nur SVG).",
        "err.zip_too_large": "Das ZIP-Archiv ist zu groß. Bitte weniger oder kleinere Dateien auswählen.",
        "err.batch_timeout": "Der Stapel-Export hat zu lange gedauert. Bitte weniger oder kleinere Dateien auswählen.",
        "err.batch_unexpected": "Beim Erstellen des ZIP-Archivs ist ein unerwarteter Fehler aufgetreten.",
        "err.pdfinfo_missing": "PDF-Referenzen benötigen poppler-utils (pdfinfo) auf dem Server.",
        "err.no_pdf": "Keine PDF-Datei übermittelt.",
        "err.empty_pdf": "Die PDF-Datei ist leer.",
        "err.pdf_too_large": "Die PDF-Datei ist größer als {max_mb} MB.",
        "err.invalid_pdf": "Bitte eine gültige PDF-Datei als Größenreferenz wählen.",
        "err.pdf_unreadable": "Die PDF-Datei konnte nicht gelesen werden.",
        "err.pdf_no_size": "Die Seitengröße der PDF-Datei konnte nicht ermittelt werden.",
        "err.pdf_page_too_large": "Die PDF-Seite ist größer als 2000 mm. Bitte ein kleineres Referenzformat wählen.",
        "err.pdf_timeout": "Die PDF-Prüfung hat zu lange gedauert.",
        # Presets
        "preset.logo_sharp.label": "Logo Scharf",
        "preset.logo_sharp.desc": "Präzise Ecken und saubere Kanten für Logos und Icons.",
        "preset.sketch_drawing.label": "Skizze / Zeichnung",
        "preset.sketch_drawing.desc": "Weiche, organische Kurven für Handzeichnungen.",
        "preset.laser_stamp.label": "Laser / Stempel",
        "preset.laser_stamp.desc": "Etwas kräftigere Linien, Fleckenfilter und enger Zuschnitt.",
        "preset.technical_cad.label": "Technisch / CAD",
        "preset.technical_cad.desc": "Maximale Geometrietreue mit minimaler Glättung.",
        "preset.color_logo.label": "Farb-Logo",
        "preset.color_logo.desc": "Saubere geschichtete Farbflächen für Logos und flache Grafiken.",
        "preset.color_illustration.label": "Farb-Illustration",
        "preset.color_illustration.desc": "Höhere Farbpräzision und weiche Kurven für Illustrationen.",
    },
}


def normalize_lang(raw: str | None) -> str | None:
    if not raw:
        return None
    primary = raw.strip().lower().split("-", 1)[0].split("_", 1)[0]
    if primary in SUPPORTED_LANGS:
        return primary
    return None


def detect_lang(req: Request) -> str:
    """Detect preferred UI language from ?lang=, cookie vs_lang, or Accept-Language."""
    query_lang = normalize_lang(req.args.get("lang"))
    if query_lang:
        return query_lang

    cookie_lang = normalize_lang(req.cookies.get("vs_lang"))
    if cookie_lang:
        return cookie_lang

    header = req.headers.get("Accept-Language", "")
    if header:
        # Parse quality-weighted language preferences
        candidates: list[tuple[float, str]] = []
        for part in header.split(","):
            piece = part.strip()
            if not piece:
                continue
            segments = [s.strip() for s in piece.split(";")]
            lang_code = normalize_lang(segments[0])
            if not lang_code:
                continue
            q = 1.0
            for seg in segments[1:]:
                if seg.startswith("q="):
                    try:
                        q = float(seg[2:])
                    except ValueError:
                        q = 0.0
            candidates.append((q, lang_code))
        if candidates:
            candidates.sort(key=lambda item: item[0], reverse=True)
            return candidates[0][1]

    return DEFAULT_LANG


def t(key: str, lang: str = DEFAULT_LANG, **kwargs: Any) -> str:
    """Translate a message key into `lang`, falling back to English then the key."""
    norm = normalize_lang(lang) or DEFAULT_LANG
    table = TRANSLATIONS.get(norm, TRANSLATIONS[DEFAULT_LANG])
    template = table.get(key) or TRANSLATIONS[DEFAULT_LANG].get(key) or key
    if kwargs:
        try:
            return template.format(**kwargs)
        except (KeyError, ValueError):
            return template
    return template
