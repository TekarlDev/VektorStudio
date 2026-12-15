(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);

  /* ---------- Bootstrap JSON ---------- */

  function readJsonScript(id, fallback) {
    const node = $(id);
    if (!node) return fallback;
    try {
      const parsed = JSON.parse(node.textContent || "");
      return parsed ?? fallback;
    } catch {
      return fallback;
    }
  }

  const rawConfig = readJsonScript("vs-bootstrap", {});
  const CONFIG = {
    max_upload_bytes: Number(rawConfig.max_upload_bytes) || 25 * 1024 * 1024,
    max_batch_items: Number(rawConfig.max_batch_items) || 20,
    max_batch_total_bytes: Number(rawConfig.max_batch_total_bytes) || 100 * 1024 * 1024,
    job_ttl_seconds: Number(rawConfig.job_ttl_seconds) || 1800,
    public_demo_mode: Boolean(rawConfig.public_demo_mode),
    potrace_available: rawConfig.potrace_available !== false,
    vtracer_available: Boolean(rawConfig.vtracer_available),
    pdfinfo_available: rawConfig.pdfinfo_available !== false,
    lang: rawConfig.lang === "de" ? "de" : "en",
  };

  const DEFAULT_PRESETS = [
    {
      id: "logo_sharp",
      mode: "bw",
      settings: { turdsize: 2, corners: 20, optimize: 20, line_weight: 0 },
    },
    {
      id: "sketch_drawing",
      mode: "bw",
      settings: { turdsize: 4, corners: 85, optimize: 35, line_weight: 0 },
    },
    {
      id: "laser_stamp",
      mode: "bw",
      settings: { turdsize: 6, corners: 45, optimize: 25, line_weight: 1, crop: true },
    },
    {
      id: "technical_cad",
      mode: "bw",
      settings: { turdsize: 1, corners: 10, optimize: 10, line_weight: 0 },
    },
    {
      id: "color_logo",
      mode: "color",
      settings: {
        colormode: "color",
        hierarchical: "stacked",
        trace_mode: "spline",
        filter_speckle: 4,
        color_precision: 6,
        layer_difference: 16,
        corner_threshold: 45,
        path_precision: 3,
      },
    },
    {
      id: "color_illustration",
      mode: "color",
      settings: {
        colormode: "color",
        hierarchical: "stacked",
        trace_mode: "spline",
        filter_speckle: 6,
        color_precision: 7,
        layer_difference: 12,
        corner_threshold: 65,
        path_precision: 3,
      },
    },
  ];

  const DEFAULT_PAGE_SIZES = [
    { id: "a4", label: "A4", width: 210.0, height: 297.0, unit: "mm" },
    { id: "a5", label: "A5", width: 148.0, height: 210.0, unit: "mm" },
    { id: "a6", label: "A6", width: 105.0, height: 148.0, unit: "mm" },
    { id: "us_letter", label: "US Letter", width: 215.9, height: 279.4, unit: "mm" },
    { id: "sticker_50", label: "Sticker 50×50 mm", width: 50.0, height: 50.0, unit: "mm" },
    { id: "badge_100", label: "Badge 100×100 mm", width: 100.0, height: 100.0, unit: "mm" },
  ];

  const rawPresets = readJsonScript("vs-presets", []);
  const PRESETS = Array.isArray(rawPresets) && rawPresets.length ? rawPresets : DEFAULT_PRESETS;

  const rawPageSizes = readJsonScript("vs-page-sizes", []);
  const PAGE_SIZES = Array.isArray(rawPageSizes) && rawPageSizes.length ? rawPageSizes : DEFAULT_PAGE_SIZES;

  /* ---------- i18n Dictionary (EN default + DE) ---------- */

  const I18N = {
    en: {
      pageTitle: "VektorStudio · Raster-to-Vector Workbench",
      skipToContent: "Skip to content",
      brandSub: "Raster-to-Vector Workbench · Print, Plotter, Laser & Web",
      badgeDemo: "Public Demo",
      badgeSelfHosted: "Self-hosted · Local",
      langSwitchAria: "Language",
      themeSwitchAria: "Color theme",
      themeLight: "Light theme",
      themeSystem: "System theme",
      themeDark: "Dark theme",
      alertNoEnginesTitle: "No tracing engines available.",
      alertNoEnginesBody: "Install Potrace and/or VTracer on the server and restart VektorStudio.",
      alertNoPotraceTitle: "Potrace is not installed.",
      alertNoPotraceBody: "B&W tracing (SVG, PDF, EPS, PS, DXF) is unavailable. Color tracing via VTracer remains active.",
      stepUploadTitle: "Select Images",
      clearAll: "Clear all",
      dropTitle: "Drop images here",
      dropTitleMore: "Add more images",
      dropOr: "or",
      dropBrowse: "browse files",
      dropFormatsTpl: "PNG · JPG · WebP · BMP · TIFF · GIF  |  up to {maxFiles} files · max {maxFile} each",
      fileListAria: "Selected images",
      pasteTipPrefix: "Tip: Paste images directly from clipboard with",
      stepSettingsTitle: "Tracing & Export Settings",
      reset: "Reset",
      modeSwitchAria: "Tracing engine mode",
      modeBwTitle: "B&W · Potrace",
      modeColorTitle: "Color · VTracer",
      modeColorSub: "Full-color SVG",
      vtracerUnavailable: "VTracer is not installed on this server",
      presetsLabel: "Quick Presets",
      presetsAria: "Workflow presets",
      thresholdLabel: "Threshold",
      thresholdHint: "Higher captures lighter lines. Lower keeps only darker areas.",
      turdsizeLabel: "Details / Despeckle",
      turdsizeHint: "Removes small speckles and dust. Higher produces cleaner, smaller files.",
      cornersLabel: "Corner Smoothness",
      cornersHint: "Left = crisp corners for logos & CAD. Right = soft curves for sketches.",
      optimizeLabel: "Curve Optimization",
      optimizeHint: "Higher reduces path nodes for smoother, lighter vector output.",
      lineWeightLabel: "Line Weight",
      lineScopeAria: "Apply line weight to",
      scopeAll: "All images",
      scopeActive: "Active image only",
      scopeReset: "Use global",
      lineWeightHint: "Thins (−2) or thickens (+5) lines prior to tracing (morphological pre-pass).",
      lineWeightHintItemOverride: "Only for “{name}”. Other images keep their own values.",
      lineWeightHintItemInherit: "Only for “{name}”. Starts from the global value.",
      lineWeightHintGlobalWithOverrides: "Applies to all images without an override. Custom per-image values stay intact.",
      fgColorLabel: "Foreground Color",
      fgColorHint: "Applies to SVG, PDF, EPS & PS. DXF remains monochrome.",
      invertLabel: "Invert",
      invertSub: "Light lines on dark background",
      cropLabel: "Crop to content",
      cropSub: "Trim empty margins (--tight)",
      colorPrecisionLabel: "Color Precision",
      colorPrecisionHint: "Significant bits per RGB channel. Lower merges similar tones into cleaner flats.",
      filterSpeckleLabel: "Filter Speckle",
      filterSpeckleHint: "Discards tiny color islands smaller than this threshold.",
      layerDifferenceLabel: "Layer Difference",
      layerDifferenceHint: "Minimum color distance between gradient layers. Higher = fewer layers.",
      cornerThresholdLabel: "Corner Threshold",
      cornerThresholdHint: "Minimum angle to treat a vertex as a sharp corner.",
      spliceThresholdLabel: "Splice Threshold",
      spliceThresholdHint: "Minimum angle displacement to splice curves into smooth splines.",
      pathPrecisionLabel: "Path Precision",
      pathPrecisionHint: "Decimal digits in SVG path coordinates. Lower yields smaller files.",
      curveModeLabel: "Curve Mode",
      curveSpline: "Spline (Smooth)",
      curvePolygon: "Polygon (Sharp)",
      curveNone: "Pixel (Exact)",
      layeringLabel: "Layering",
      layerStacked: "Stacked",
      layerCutout: "Cutout (Non-overlapping)",
      whiteBgLabel: "White background",
      whiteBgSub: "Adds an opaque white backdrop to SVG export",
      fixedSizeLabel: "Fixed export size",
      fixedSizeSub: "Exact physical dimensions for SVG, PDF, EPS & PS",
      pageSizesAria: "Quick page sizes",
      widthLabel: "Width",
      heightLabel: "Height",
      unitLabel: "Unit",
      dpiLabel: "Resolution for px",
      keepAspectLabel: "Keep aspect ratio (fit inside)",
      fixedSizeHint: "Output canvas uses these exact dimensions. Uncheck fit to stretch. DXF stays in drawing units.",
      pdfRefBtn: "Import size from PDF",
      pdfinfoUnavailable: "pdfinfo is not available on this server",
      pdfRefDefault: "Uses first PDF page as size reference.",
      pdfReading: "Reading PDF page size…",
      pdfImported: "{w} × {h} mm applied",
      pdfImportedPages: "{w} × {h} mm applied ({n} {unit})",
      pageSingular: "page",
      pagePlural: "pages",
      pdfError: "Could not read PDF size.",
      previewHeading: "Preview",
      previewViewAria: "Preview mode",
      tabVector: "Vector",
      tabOriginal: "Original",
      tabSplit: "Split",
      statusReady: "Ready",
      statusVectorizing: "Vectorizing…",
      statusUpdating: "Updating…",
      statusWaiting: "Queued…",
      statusDone: "Done",
      statusNoPaths: "No shapes detected — try adjusting the threshold.",
      statusPreparing: "Analyzing image…",
      statusFailed: "Vectorization failed.",
      statusTimeout: "Vectorization timed out. Please try again.",
      statusOffline: "Cannot reach the server. Is VektorStudio running?",
      statusRateLimit: "Rate limit reached — retrying in {s}s…",
      noFileSelected: "No image selected",
      zoomControlsAria: "Zoom controls",
      zoomOut: "Zoom out",
      zoomIn: "Zoom in",
      zoomFit: "Fit",
      checkerToggleTitle: "Toggle transparency checkerboard",
      emptyStageHint: "Drop an image or select one from the queue to preview the vector result.",
      originalAlt: "Original raster image",
      vectorAlt: "Vectorized preview",
      splitSliderAria: "Before and after comparison slider",
      formatLabel: "Output format",
      fmtSvg: "SVG · Web & Design",
      fmtPdf: "PDF · Print",
      fmtEps: "EPS · Print",
      fmtPs: "PS · PostScript",
      fmtDxf: "DXF · CAD / Plotter",
      downloadBtn: "Download",
      zipBtnEmpty: "As ZIP",
      zipBtnEmptyTitle: "No completed images yet",
      zipBtnAll: "All as ZIP ({n})",
      zipBtnAllTitle: "Archive all {n} images as {fmt}",
      zipBtnPartial: "Completed as ZIP ({done}/{total})",
      zipBtnPartialTitle: "Includes {done} of {total} completed images; pending or failed items are skipped.",
      colorSvgOnlyHint: "Color mode exports SVG only. Switch to B&W · Potrace for PDF, EPS, PS, or DXF.",
      privacyLocal: "Processed on this server. Temporary files are deleted automatically after {ttl}.",
      privacyDemo: "Public demo instance. Uploaded images are deleted automatically after {ttl}.",
      footerEnginesPrefix: "Powered by",
      footerSponsor: "Sponsor",
      footerCommercialPrefix: "Commercial license, higher limits, or custom workflow?",
      footerCommercialLink: "Get in touch.",
      stateProcessing: "Running",
      stateUpdating: "Updating",
      statePending: "Queued",
      stateDone: "Done",
      stateError: "Error",
      removeAria: "Remove {name}",
      removeTitle: "Remove",
      confirmClearAll: "Remove all selected images?",
      summarySingle: "1 image · {size}",
      summaryPlural: "{n} images · {size}",
      queueProcessing: "Processing {cur} of {total}…",
      queuePending: "{done} of {total} done · updates pending",
      queueErrors: "{done} of {total} done · {errors} failed",
      queueDone: "{done} of {total} done",
      rejectMaxFiles: "Maximum {n} images allowed",
      rejectUnsupported: "{name}: unsupported image format",
      rejectTooLarge: "{name}: exceeds {max}",
      rejectTotalTooLarge: "Total batch size exceeds {max}",
      rejectNoneValid: "No valid images selected.",
      addedWithReject: "{n} added · {reason}",
      metaCropped: "cropped",
      metaResized: "resized",
      metaTargetSuffix: "target",
      metaSourcePrefix: "Source:",
      metaPathSingular: "path",
      metaPathPlural: "paths",
      metaEngineBw: "Potrace · B&W",
      metaEngineColor: "VTracer · Color",
      lineOverrideTag: "Line {val}",
      downloadPreparing: "Preparing {fmt}…",
      downloadStarted: "Download started",
      downloadFailed: "Download failed.",
      zipPreparing: "Building ZIP ({n} {unit})…",
      zipImageSingular: "image",
      zipImagePlural: "images",
      zipStarted: "ZIP download started",
      zipFailed: "ZIP download failed.",
      ttlMinutes: "{n} min",
      ttlSeconds: "{n} s",
      presets: {
        logo_sharp: "Logo Sharp",
        sketch_drawing: "Sketch / Drawing",
        laser_stamp: "Laser / Stamp",
        technical_cad: "Technical / CAD",
        color_logo: "Color Logo",
        color_illustration: "Color Illustration",
      },
      presetDesc: {
        logo_sharp: "Crisp corners and clean edges for monochrome logos & icons",
        sketch_drawing: "Smooth organic curves for hand-drawn sketches & ink art",
        laser_stamp: "Reinforced lines, despeckled and tightly cropped for laser/CNC & stamps",
        technical_cad: "High-precision sharp vertices for blueprints, schematics & CAD",
        color_logo: "Clean multi-color flat shapes for brand marks & emblems",
        color_illustration: "Rich color fidelity with smooth splines for artwork & illustrations",
      },
    },
    de: {
      pageTitle: "VektorStudio · Raster-zu-Vektor-Werkbank",
      skipToContent: "Zum Inhalt springen",
      brandSub: "Raster-zu-Vektor-Werkbank · Druck, Plotter, Laser & Web",
      badgeDemo: "Öffentliche Demo",
      badgeSelfHosted: "Self-Hosted · Lokal",
      langSwitchAria: "Sprache",
      themeSwitchAria: "Farbschema",
      themeLight: "Helles Design",
      themeSystem: "Systemdesign",
      themeDark: "Dunkles Design",
      alertNoEnginesTitle: "Keine Tracing-Engines verfügbar.",
      alertNoEnginesBody: "Bitte Potrace und/oder VTracer auf dem Server installieren und VektorStudio neu starten.",
      alertNoPotraceTitle: "Potrace ist nicht installiert.",
      alertNoPotraceBody: "S/W-Tracing (SVG, PDF, EPS, PS, DXF) ist nicht verfügbar. Farb-Tracing über VTracer bleibt aktiv.",
      stepUploadTitle: "Bilder wählen",
      clearAll: "Alle entfernen",
      dropTitle: "Bilder hierher ziehen",
      dropTitleMore: "Weitere Bilder hinzufügen",
      dropOr: "oder",
      dropBrowse: "Dateien auswählen",
      dropFormatsTpl: "PNG · JPG · WebP · BMP · TIFF · GIF  |  bis zu {maxFiles} Bilder · je max. {maxFile}",
      fileListAria: "Ausgewählte Bilder",
      pasteTipPrefix: "Tipp: Bilder direkt aus der Zwischenablage einfügen mit",
      stepSettingsTitle: "Tracing- & Export-Einstellungen",
      reset: "Zurücksetzen",
      modeSwitchAria: "Tracing-Modus",
      modeBwTitle: "S/W · Potrace",
      modeColorTitle: "Farbe · VTracer",
      modeColorSub: "Mehrfarbiges SVG",
      vtracerUnavailable: "VTracer ist auf diesem Server nicht installiert",
      presetsLabel: "Schnell-Presets",
      presetsAria: "Workflow-Presets",
      thresholdLabel: "Schwellwert",
      thresholdHint: "Höher = auch helle Linien werden übernommen. Niedriger = nur dunkle Bereiche.",
      turdsizeLabel: "Details / Speckle",
      turdsizeHint: "Entfernt kleine Punkte und Staub. Höher = aufgeräumtere, kleinere Datei.",
      cornersLabel: "Ecken-Glättung",
      cornersHint: "Links = scharfe Kanten für Logos & CAD. Rechts = weiche Kurven für Zeichnungen.",
      optimizeLabel: "Kurven optimieren",
      optimizeHint: "Höher = weniger Pfadpunkte für glattere, leichtere Vektordateien.",
      lineWeightLabel: "Linienstärke",
      lineScopeAria: "Linienstärke anwenden auf",
      scopeAll: "Alle Bilder",
      scopeActive: "Nur aktives Bild",
      scopeReset: "Auf global",
      lineWeightHint: "Verdünnt (−2) oder verstärkt (+5) Linien vor dem Tracing (morphologischer Vorlauf).",
      lineWeightHintItemOverride: "Nur für „{name}“. Andere Bilder behalten ihren eigenen Wert.",
      lineWeightHintItemInherit: "Nur für „{name}“. Startet beim globalen Wert.",
      lineWeightHintGlobalWithOverrides: "Gilt für alle Bilder ohne eigenen Wert. Bilder mit Override bleiben unverändert.",
      fgColorLabel: "Vektor-Farbe",
      fgColorHint: "Gilt für SVG, PDF, EPS & PS. DXF bleibt einfarbig.",
      invertLabel: "Invertieren",
      invertSub: "Helle Linien auf dunklem Grund",
      cropLabel: "Auf Inhalt zuschneiden",
      cropSub: "Leere Ränder entfernen (--tight)",
      colorPrecisionLabel: "Farbpräzision",
      colorPrecisionHint: "Signifikante Bits pro RGB-Kanal. Niedriger fasst ähnliche Töne sauberer zusammen.",
      filterSpeckleLabel: "Speckle-Filter",
      filterSpeckleHint: "Verwirft winzige Farbflächen unterhalb dieser Größe.",
      layerDifferenceLabel: "Ebenen-Abstand",
      layerDifferenceHint: "Mindest-Farbabstand zwischen Farbebenen. Höher = weniger Ebenen.",
      cornerThresholdLabel: "Ecken-Winkel",
      cornerThresholdHint: "Mindestwinkel, ab dem ein Punkt als scharfe Ecke behandelt wird.",
      spliceThresholdLabel: "Splice-Winkel",
      spliceThresholdHint: "Mindest-Winkeländerung zum Zusammenfügen weicher Kurven.",
      pathPrecisionLabel: "Pfad-Präzision",
      pathPrecisionHint: "Nachkommastellen der SVG-Koordinaten. Niedriger ergibt kleinere Dateien.",
      curveModeLabel: "Kurvenmodus",
      curveSpline: "Spline (Weich)",
      curvePolygon: "Polygon (Scharf)",
      curveNone: "Pixel (Exakt)",
      layeringLabel: "Ebenen-Modus",
      layerStacked: "Gestapelt (Stacked)",
      layerCutout: "Ausgespart (Cutout)",
      whiteBgLabel: "Weißer Hintergrund",
      whiteBgSub: "Fügt dem SVG-Export einen weißen Hintergrund hinzu",
      fixedSizeLabel: "Feste Exportgröße",
      fixedSizeSub: "Exakte physische Maße für SVG, PDF, EPS & PS",
      pageSizesAria: "Schnelle Seitenformate",
      widthLabel: "Breite",
      heightLabel: "Höhe",
      unitLabel: "Einheit",
      dpiLabel: "Auflösung für px",
      keepAspectLabel: "Seitenverhältnis beibehalten (einpassen)",
      fixedSizeHint: "Die Exportseite erhält exakt diese Maße. Ohne Einpassen wird gestreckt. DXF bleibt in Zeichnungseinheiten.",
      pdfRefBtn: "Größe aus PDF übernehmen",
      pdfinfoUnavailable: "pdfinfo ist auf diesem Server nicht verfügbar",
      pdfRefDefault: "Erste PDF-Seite als Größenreferenz.",
      pdfReading: "Lese PDF-Seitengröße …",
      pdfImported: "{w} × {h} mm übernommen",
      pdfImportedPages: "{w} × {h} mm übernommen ({n} {unit})",
      pageSingular: "Seite",
      pagePlural: "Seiten",
      pdfError: "PDF-Größe konnte nicht gelesen werden.",
      previewHeading: "Vorschau",
      previewViewAria: "Vorschau-Ansicht",
      tabVector: "Vektor",
      tabOriginal: "Original",
      tabSplit: "Vergleich",
      statusReady: "Bereit",
      statusVectorizing: "Vektorisiere …",
      statusUpdating: "Wird aktualisiert …",
      statusWaiting: "Wartet …",
      statusDone: "Fertig",
      statusNoPaths: "Keine Flächen erkannt – Schwellwert anpassen.",
      statusPreparing: "Bild wird analysiert …",
      statusFailed: "Vektorisierung fehlgeschlagen.",
      statusTimeout: "Zeitüberschreitung bei der Vektorisierung. Bitte erneut versuchen.",
      statusOffline: "Server nicht erreichbar. Läuft VektorStudio noch?",
      statusRateLimit: "Rate-Limit erreicht – neuer Versuch in {s} s …",
      noFileSelected: "Kein Bild ausgewählt",
      zoomControlsAria: "Zoom-Steuerung",
      zoomOut: "Verkleinern",
      zoomIn: "Vergrößern",
      zoomFit: "Einpassen",
      checkerToggleTitle: "Transparenz-Schachbrett umschalten",
      emptyStageHint: "Bild hierher ziehen oder aus der Liste wählen – die Vorschau erscheint hier.",
      originalAlt: "Originalbild",
      vectorAlt: "Vektorisierte Vorschau",
      splitSliderAria: "Vorher-Nachher-Vergleichsregler",
      formatLabel: "Ausgabeformat",
      fmtSvg: "SVG · Web & Design",
      fmtPdf: "PDF · Druck",
      fmtEps: "EPS · Druck",
      fmtPs: "PS · PostScript",
      fmtDxf: "DXF · CAD / Plotter",
      downloadBtn: "Herunterladen",
      zipBtnEmpty: "Als ZIP",
      zipBtnEmptyTitle: "Noch keine fertigen Bilder",
      zipBtnAll: "Alle als ZIP ({n})",
      zipBtnAllTitle: "Alle {n} Bilder als {fmt} archivieren",
      zipBtnPartial: "Fertige als ZIP ({done}/{total})",
      zipBtnPartialTitle: "Enthält {done} von {total} fertigen Bildern; offene oder fehlerhafte werden ausgelassen.",
      colorSvgOnlyHint: "Der Farbmodus exportiert ausschließlich SVG. Für PDF, EPS, PS oder DXF zu S/W · Potrace wechseln.",
      privacyLocal: "Verarbeitung auf diesem Server. Temporäre Dateien werden nach {ttl} automatisch gelöscht.",
      privacyDemo: "Öffentliche Demo-Instanz. Hochgeladene Bilder werden nach {ttl} automatisch gelöscht.",
      footerEnginesPrefix: "Betrieben mit",
      footerSponsor: "Unterstützen",
      footerCommercialPrefix: "Kommerzielle Lizenz, höhere Limits oder eigener Workflow?",
      footerCommercialLink: "Kontakt aufnehmen.",
      stateProcessing: "Läuft",
      stateUpdating: "Aktualisiert",
      statePending: "Wartet",
      stateDone: "Fertig",
      stateError: "Fehler",
      removeAria: "{name} entfernen",
      removeTitle: "Entfernen",
      confirmClearAll: "Alle ausgewählten Bilder entfernen?",
      summarySingle: "1 Bild · {size}",
      summaryPlural: "{n} Bilder · {size}",
      queueProcessing: "Verarbeite {cur} von {total} …",
      queuePending: "{done} von {total} fertig · Änderungen ausstehend",
      queueErrors: "{done} von {total} fertig · {errors} Fehler",
      queueDone: "{done} von {total} fertig",
      rejectMaxFiles: "Maximal {n} Bilder erlaubt",
      rejectUnsupported: "{name}: kein unterstütztes Bildformat",
      rejectTooLarge: "{name}: größer als {max}",
      rejectTotalTooLarge: "Gesamtgröße überschreitet {max}",
      rejectNoneValid: "Keine gültigen Bilder ausgewählt.",
      addedWithReject: "{n} hinzugefügt · {reason}",
      metaCropped: "zugeschnitten",
      metaResized: "skaliert",
      metaTargetSuffix: "Ziel",
      metaSourcePrefix: "Quelle:",
      metaPathSingular: "Pfad",
      metaPathPlural: "Pfade",
      metaEngineBw: "Potrace · S/W",
      metaEngineColor: "VTracer · Farbe",
      lineOverrideTag: "Linie {val}",
      downloadPreparing: "Bereite {fmt} vor …",
      downloadStarted: "Download gestartet",
      downloadFailed: "Download fehlgeschlagen.",
      zipPreparing: "Erstelle ZIP ({n} {unit}) …",
      zipImageSingular: "Bild",
      zipImagePlural: "Bilder",
      zipStarted: "ZIP-Download gestartet",
      zipFailed: "ZIP-Download fehlgeschlagen.",
      ttlMinutes: "{n} Min.",
      ttlSeconds: "{n} Sek.",
      presets: {
        logo_sharp: "Logo Scharf",
        sketch_drawing: "Skizze / Zeichnung",
        laser_stamp: "Laser / Stempel",
        technical_cad: "Technik / CAD",
        color_logo: "Farb-Logo",
        color_illustration: "Farb-Illustration",
      },
      presetDesc: {
        logo_sharp: "Scharfe Ecken und saubere Kanten für einfarbige Logos & Icons",
        sketch_drawing: "Weiche, organische Kurven für Handskizzen & Tuschezeichnungen",
        laser_stamp: "Verstärkte Linien, bereinigt und eng zugeschnitten für Laser/CNC & Stempel",
        technical_cad: "Hochpräzise scharfe Eckpunkte für Baupläne, Schaltpläne & CAD",
        color_logo: "Saubere mehrfarbige Flächen für Markenlogos & Embleme",
        color_illustration: "Hohe Farbtreue mit geschmeidigen Splines für Illustrationen & Grafik",
      },
    },
  };

  /* ---------- DOM References ---------- */

  const els = {
    langEn: $("langEn"),
    langDe: $("langDe"),
    themeLight: $("themeLight"),
    themeSystem: $("themeSystem"),
    themeDark: $("themeDark"),
    dropzone: $("dropzone"),
    fileInput: $("fileInput"),
    clearAll: $("clearAll"),
    dropTitle: $("dropTitle"),
    dropFormats: $("dropFormats"),
    fileList: $("fileList"),
    listFooter: $("listFooter"),
    listSummary: $("listSummary"),
    queueInfo: $("queueInfo"),
    pasteModKey: $("pasteModKey"),
    resetBtn: $("resetBtn"),
    modeBwBtn: $("modeBwBtn"),
    modeColorBtn: $("modeColorBtn"),
    presetStrip: $("presetStrip"),
    bwControls: $("bwControls"),
    colorControls: $("colorControls"),
    // B&W controls
    threshold: $("threshold"),
    thresholdOut: $("thresholdOut"),
    turdsize: $("turdsize"),
    turdsizeOut: $("turdsizeOut"),
    corners: $("corners"),
    cornersOut: $("cornersOut"),
    optimize: $("optimize"),
    optimizeOut: $("optimizeOut"),
    lineWeight: $("lineWeight"),
    lineWeightOut: $("lineWeightOut"),
    lineWeightHint: $("lineWeightHint"),
    lineScopeAll: $("lineScopeAll"),
    lineScopeItem: $("lineScopeItem"),
    lineWeightReset: $("lineWeightReset"),
    color: $("color"),
    colorOut: $("colorOut"),
    invert: $("invert"),
    crop: $("crop"),
    // Color controls
    colorPrecision: $("colorPrecision"),
    colorPrecisionOut: $("colorPrecisionOut"),
    filterSpeckle: $("filterSpeckle"),
    filterSpeckleOut: $("filterSpeckleOut"),
    layerDifference: $("layerDifference"),
    layerDifferenceOut: $("layerDifferenceOut"),
    cornerThreshold: $("cornerThreshold"),
    cornerThresholdOut: $("cornerThresholdOut"),
    spliceThreshold: $("spliceThreshold"),
    spliceThresholdOut: $("spliceThresholdOut"),
    pathPrecision: $("pathPrecision"),
    pathPrecisionOut: $("pathPrecisionOut"),
    traceMode: $("traceMode"),
    hierarchical: $("hierarchical"),
    // Shared & target size
    whitebg: $("whitebg"),
    fixedSize: $("fixedSize"),
    pageSizePills: $("pageSizePills"),
    targetFields: $("targetFields"),
    targetWidth: $("targetWidth"),
    targetHeight: $("targetHeight"),
    targetUnit: $("targetUnit"),
    targetDpi: $("targetDpi"),
    dpiField: $("dpiField"),
    keepAspect: $("keepAspect"),
    pdfRefBtn: $("pdfRefBtn"),
    pdfRefInput: $("pdfRefInput"),
    pdfRefInfo: $("pdfRefInfo"),
    // Preview & export
    tabVector: $("tabVector"),
    tabOriginal: $("tabOriginal"),
    tabSplit: $("tabSplit"),
    status: $("status"),
    activeFile: $("activeFile"),
    zoomOutBtn: $("zoomOutBtn"),
    zoomFitBtn: $("zoomFitBtn"),
    zoom100Btn: $("zoom100Btn"),
    zoom200Btn: $("zoom200Btn"),
    zoomInBtn: $("zoomInBtn"),
    checkerToggle: $("checkerToggle"),
    stage: $("stage"),
    stageViewport: $("stageViewport"),
    stageCanvas: $("stageCanvas"),
    emptyState: $("emptyState"),
    originalImg: $("originalImg"),
    vectorImg: $("vectorImg"),
    splitOverlay: $("splitOverlay"),
    splitHandle: $("splitHandle"),
    spinner: $("spinner"),
    meta: $("meta"),
    metaEngine: $("metaEngine"),
    metaDims: $("metaDims"),
    metaPaths: $("metaPaths"),
    metaSize: $("metaSize"),
    metaTarget: $("metaTarget"),
    format: $("format"),
    formatHint: $("formatHint"),
    downloadBtn: $("downloadBtn"),
    zipBtn: $("zipBtn"),
    privacyNote: $("privacyNote"),
  };

  /* ---------- Defaults & State ---------- */

  const UNIT_MM = { mm: 1, cm: 10, in: 25.4 };
  const TARGET_DEFAULTS = {
    mm: { width: 150, height: 100 },
    cm: { width: 15, height: 10 },
    in: { width: 5.91, height: 3.94 },
  };

  const DEFAULTS = {
    bw: {
      threshold: 50,
      turdsize: 2,
      corners: 75,
      optimize: 20,
      lineWeight: 0,
      color: "#111827",
      invert: false,
      crop: false,
    },
    color: {
      colorPrecision: 6,
      filterSpeckle: 4,
      layerDifference: 16,
      cornerThreshold: 60,
      spliceThreshold: 45,
      pathPrecision: 3,
      traceMode: "spline",
      hierarchical: "stacked",
      lengthThreshold: 4.0,
    },
    shared: {
      whitebg: false,
      fixedSize: false,
      targetWidth: 150,
      targetHeight: 100,
      targetUnit: "mm",
      targetDpi: 96,
      keepAspect: true,
    },
  };

  function initialLang() {
    try {
      const urlLang = new URLSearchParams(window.location.search).get("lang");
      if (urlLang === "en" || urlLang === "de") {
        try {
          localStorage.setItem("vs_lang", urlLang);
        } catch { /* ignore storage restrictions */ }
        return urlLang;
      }
    } catch { /* ignore */ }
    try {
      const saved = localStorage.getItem("vs_lang");
      if (saved === "en" || saved === "de") return saved;
    } catch { /* ignore storage restrictions */ }
    return CONFIG.lang === "de" ? "de" : "en";
  }

  function initialTheme() {
    try {
      const saved = localStorage.getItem("vs_theme");
      if (saved === "light" || saved === "dark" || saved === "system") return saved;
    } catch { /* ignore */ }
    return "system";
  }

  const state = {
    lang: initialLang(),
    theme: initialTheme(),
    mode: CONFIG.potrace_available ? "bw" : (CONFIG.vtracer_available ? "color" : "bw"),
    activePresetId: null,
    activePageSizeId: null,
    items: [],
    activeKey: null,
    nextKey: 1,
    settingsVersion: 0,
    processing: false,
    queueTimer: null,
    activeController: null,
    activeRequestKey: null,
    activeRequestVersion: -1,
    activeRequestRev: -1,
    rateLimitTimer: null,
    rateLimitUntil: 0,
    autoThreshold: null,
    thresholdTouched: false,
    intakeToken: 0,
    view: "vector", // "vector" | "original" | "split"
    manualView: false,
    splitPos: 50,
    zoom: "fit", // "fit" or number (e.g. 1, 1.5, 2)
    panX: 0,
    panY: 0,
    checker: true,
    downloading: false,
    zipBusy: false,
    lineScope: "all",
    globalLineWeight: 0,
    pdfBusy: false,
    nextQueueDelay: 0,
    pdfImportedMeta: null,
  };

  /* ---------- i18n Helpers ---------- */

  function t(key, vars = null) {
    const dict = I18N[state.lang] || I18N.en;
    let str = dict[key] ?? I18N.en[key] ?? key;
    if (vars && typeof str === "string") {
      for (const [k, v] of Object.entries(vars)) {
        str = str.replaceAll(`{${k}}`, String(v));
      }
    }
    return str;
  }

  function numberLocale() {
    return state.lang === "de" ? "de-DE" : "en-US";
  }

  function formatNumber(n, maxFrac = 0) {
    return new Intl.NumberFormat(numberLocale(), { maximumFractionDigits: maxFrac }).format(n);
  }

  function formatBytes(bytes) {
    if (!Number.isFinite(bytes) || bytes <= 0) return "0 KB";
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) {
      return `${formatNumber(bytes / 1024, 1)} KB`;
    }
    return `${formatNumber(bytes / (1024 * 1024), 2)} MB`;
  }

  function formatTtl(seconds) {
    if (seconds >= 60) {
      return t("ttlMinutes", { n: Math.round(seconds / 60) });
    }
    return t("ttlSeconds", { n: seconds });
  }

  function presetLabel(preset) {
    if (preset.label && typeof preset.label === "object") {
      return preset.label[state.lang] || preset.label.en || preset.id;
    }
    const langKey = `label_${state.lang}`;
    if (preset[langKey]) return preset[langKey];
    const fromDict = I18N[state.lang]?.presets?.[preset.id];
    if (fromDict) return fromDict;
    return preset.label || preset.name || preset.id;
  }

  function presetDescription(preset) {
    if (preset.description && typeof preset.description === "object") {
      return preset.description[state.lang] || preset.description.en || "";
    }
    const langKey = `description_${state.lang}`;
    if (preset[langKey]) return preset[langKey];
    const fromDict = I18N[state.lang]?.presetDesc?.[preset.id];
    if (fromDict) return fromDict;
    return typeof preset.description === "string" ? preset.description : "";
  }

  function applyTranslations() {
    document.documentElement.lang = state.lang;
    document.title = t("pageTitle");

    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (key) el.textContent = t(key);
    });
    document.querySelectorAll("[data-i18n-title]").forEach((el) => {
      const key = el.getAttribute("data-i18n-title");
      if (key) el.title = t(key);
    });
    document.querySelectorAll("[data-i18n-aria]").forEach((el) => {
      const key = el.getAttribute("data-i18n-aria");
      if (key) el.setAttribute("aria-label", t(key));
    });
    document.querySelectorAll("[data-i18n-alt]").forEach((el) => {
      const key = el.getAttribute("data-i18n-alt");
      if (key) el.setAttribute("alt", t(key));
    });

    // Update language toggle buttons
    els.langEn.classList.toggle("is-active", state.lang === "en");
    els.langDe.classList.toggle("is-active", state.lang === "de");
    els.langEn.setAttribute("aria-pressed", String(state.lang === "en"));
    els.langDe.setAttribute("aria-pressed", String(state.lang === "de"));

    // Platform modifier key for paste hint
    const isMac = /Mac|iPhone|iPad/i.test(navigator.platform || navigator.userAgent || "");
    if (els.pasteModKey) {
      els.pasteModKey.textContent = isMac ? "⌘" : (state.lang === "de" ? "Strg" : "Ctrl");
    }

    // Dynamic format limits
    els.dropFormats.textContent = t("dropFormatsTpl", {
      maxFiles: CONFIG.max_batch_items,
      maxFile: formatBytes(CONFIG.max_upload_bytes),
    });

    // Privacy note
    const ttlStr = formatTtl(CONFIG.job_ttl_seconds);
    els.privacyNote.textContent = CONFIG.public_demo_mode
      ? t("privacyDemo", { ttl: ttlStr })
      : t("privacyLocal", { ttl: ttlStr });

    // PDF ref info
    if (state.pdfImportedMeta) {
      const { width_mm, height_mm, pages } = state.pdfImportedMeta;
      els.pdfRefInfo.textContent = pages
        ? t("pdfImportedPages", {
          w: width_mm,
          h: height_mm,
          n: pages,
          unit: pages === 1 ? t("pageSingular") : t("pagePlural"),
        })
        : t("pdfImported", { w: width_mm, h: height_mm });
    } else {
      els.pdfRefInfo.textContent = t("pdfRefDefault");
    }

    renderPresets();
    updateControlOutputs();
    syncLineWeightControl();
    renderFileList();
    updatePreview();
    updateDownloadControls();
  }

  function setLanguage(lang) {
    if (lang !== "en" && lang !== "de") return;
    state.lang = lang;
    try {
      localStorage.setItem("vs_lang", lang);
    } catch { /* ignore */ }
    const secureFlag = window.location.protocol === "https:" ? "; Secure" : "";
    document.cookie = `vs_lang=${lang}; path=/; max-age=31536000; SameSite=Lax${secureFlag}`;
    applyTranslations();
  }

  /* ---------- Theme Switcher ---------- */

  function applyTheme(theme) {
    state.theme = theme;
    if (theme === "light" || theme === "dark") {
      document.documentElement.dataset.theme = theme;
    } else {
      delete document.documentElement.dataset.theme;
    }
    const buttons = [
      [els.themeLight, "light"],
      [els.themeSystem, "system"],
      [els.themeDark, "dark"],
    ];
    for (const [btn, val] of buttons) {
      const active = theme === val;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", String(active));
    }
    try {
      localStorage.setItem("vs_theme", theme);
    } catch { /* ignore */ }
  }

  /* ---------- Status & Helpers ---------- */

  function setStatus(text, stateName = "idle") {
    els.status.textContent = text;
    els.status.dataset.state = stateName;
  }

  function activeItem() {
    return state.items.find((item) => item.key === state.activeKey && !item.removed) || null;
  }

  function updateFill(input) {
    const min = Number(input.min);
    const max = Number(input.max);
    const val = Number(input.value);
    const pct = max > min ? ((val - min) / (max - min)) * 100 : 0;
    input.style.setProperty("--fill", `${pct}%`);
  }

  function lineWeightText(value) {
    const weight = Number(value);
    return `${weight > 0 ? "+" : ""}${weight} px`;
  }

  function updateControlOutputs() {
    const pctSuffix = state.lang === "de" ? " %" : "%";
    els.thresholdOut.textContent = `${els.threshold.value}${pctSuffix}`;
    els.turdsizeOut.textContent = `${els.turdsize.value} px`;
    els.cornersOut.textContent = `${els.corners.value}${pctSuffix}`;
    els.optimizeOut.textContent = `${els.optimize.value}${pctSuffix}`;
    els.lineWeightOut.textContent = lineWeightText(els.lineWeight.value);
    els.colorOut.textContent = els.color.value;

    els.colorPrecisionOut.textContent = els.colorPrecision.value;
    els.filterSpeckleOut.textContent = `${els.filterSpeckle.value} px`;
    els.layerDifferenceOut.textContent = els.layerDifference.value;
    els.cornerThresholdOut.textContent = `${els.cornerThreshold.value}°`;
    els.spliceThresholdOut.textContent = `${els.spliceThreshold.value}°`;
    els.pathPrecisionOut.textContent = els.pathPrecision.value;

    [
      els.threshold,
      els.turdsize,
      els.corners,
      els.optimize,
      els.lineWeight,
      els.colorPrecision,
      els.filterSpeckle,
      els.layerDifference,
      els.cornerThreshold,
      els.spliceThreshold,
      els.pathPrecision,
    ].forEach(updateFill);
  }

  /* ---------- Engine Mode Switcher ---------- */

  function setMode(mode, triggerChange = true) {
    if (mode === "color" && !CONFIG.vtracer_available) return;
    if (mode === "bw" && !CONFIG.potrace_available) return;
    state.mode = mode;

    const isBw = mode === "bw";
    els.modeBwBtn.classList.toggle("is-active", isBw);
    els.modeColorBtn.classList.toggle("is-active", !isBw);
    els.modeBwBtn.setAttribute("aria-pressed", String(isBw));
    els.modeColorBtn.setAttribute("aria-pressed", String(!isBw));

    els.bwControls.hidden = !isBw;
    els.colorControls.hidden = isBw;

    syncFormatOptions();
    if (triggerChange) {
      state.activePresetId = null;
      highlightPresets();
      markSettingsChanged(40);
    }
  }

  /* ---------- Presets & Page Sizes ---------- */

  function renderPresets() {
    els.presetStrip.replaceChildren();
    for (const preset of PRESETS) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `preset-pill${state.activePresetId === preset.id ? " is-active" : ""}`;
      btn.dataset.presetId = preset.id;
      btn.dataset.mode = preset.mode || "bw";

      const unavailable = (preset.mode === "color" && !CONFIG.vtracer_available)
        || (preset.mode !== "color" && !CONFIG.potrace_available);
      if (unavailable) {
        btn.disabled = true;
        if (preset.mode === "color") btn.title = t("vtracerUnavailable");
      } else {
        const desc = presetDescription(preset);
        if (desc) btn.title = desc;
      }

      const dot = document.createElement("span");
      dot.className = "preset-dot";
      dot.setAttribute("aria-hidden", "true");
      btn.append(dot, document.createTextNode(presetLabel(preset)));

      btn.addEventListener("click", () => applyPreset(preset));
      els.presetStrip.append(btn);
    }
  }

  function highlightPresets() {
    els.presetStrip.querySelectorAll(".preset-pill").forEach((btn) => {
      const active = btn.dataset.presetId === state.activePresetId;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", String(active));
    });
  }

  function applyPreset(preset) {
    const mode = preset.mode === "color" ? "color" : "bw";
    if (mode === "color" && !CONFIG.vtracer_available) return;
    if (mode === "bw" && !CONFIG.potrace_available) return;

    setMode(mode, false);
    const s = preset.settings || preset.params || {};

    if (mode === "bw") {
      // Reset B&W controls to defaults first to prevent stale settings from leaking
      els.turdsize.value = String(DEFAULTS.bw.turdsize);
      els.corners.value = String(DEFAULTS.bw.corners);
      els.optimize.value = String(DEFAULTS.bw.optimize);
      state.globalLineWeight = DEFAULTS.bw.lineWeight;
      if (state.lineScope === "all") els.lineWeight.value = String(DEFAULTS.bw.lineWeight);
      els.crop.checked = DEFAULTS.bw.crop;
      els.invert.checked = DEFAULTS.bw.invert;

      if (s.threshold !== undefined) {
        els.threshold.value = String(s.threshold);
        state.thresholdTouched = true;
      }
      if (s.turdsize !== undefined) els.turdsize.value = String(s.turdsize);
      if (s.corners !== undefined) {
        els.corners.value = String(s.corners);
      } else if (s.alphamax !== undefined) {
        els.corners.value = String(Math.round((Number(s.alphamax) / 1.334) * 100));
      }
      if (s.optimize !== undefined) {
        els.optimize.value = String(s.optimize);
      } else if (s.opttolerance !== undefined) {
        els.optimize.value = String(Math.round(Number(s.opttolerance) * 100));
      }
      if (s.line_weight !== undefined) {
        state.globalLineWeight = Number(s.line_weight) || 0;
        if (state.lineScope === "all") els.lineWeight.value = String(state.globalLineWeight);
      }
      if (s.crop !== undefined) els.crop.checked = Boolean(s.crop);
      if (s.invert !== undefined) els.invert.checked = Boolean(s.invert);
      if (s.color !== undefined) els.color.value = String(s.color);
    } else {
      // Reset Color controls to defaults first to prevent stale settings from leaking
      els.colorPrecision.value = String(DEFAULTS.color.colorPrecision);
      els.filterSpeckle.value = String(DEFAULTS.color.filterSpeckle);
      els.layerDifference.value = String(DEFAULTS.color.layerDifference);
      els.cornerThreshold.value = String(DEFAULTS.color.cornerThreshold);
      els.spliceThreshold.value = String(DEFAULTS.color.spliceThreshold);
      els.pathPrecision.value = String(DEFAULTS.color.pathPrecision);
      els.traceMode.value = DEFAULTS.color.traceMode;
      els.hierarchical.value = DEFAULTS.color.hierarchical;

      if (s.color_precision !== undefined) els.colorPrecision.value = String(s.color_precision);
      if (s.filter_speckle !== undefined) els.filterSpeckle.value = String(s.filter_speckle);
      if (s.layer_difference !== undefined) els.layerDifference.value = String(s.layer_difference);
      if (s.corner_threshold !== undefined) els.cornerThreshold.value = String(s.corner_threshold);
      if (s.splice_threshold !== undefined) els.spliceThreshold.value = String(s.splice_threshold);
      if (s.path_precision !== undefined) els.pathPrecision.value = String(s.path_precision);
      if (s.trace_mode !== undefined) els.traceMode.value = String(s.trace_mode);
      if (s.hierarchical !== undefined) els.hierarchical.value = String(s.hierarchical);
    }

    if (s.white_background !== undefined) {
      els.whitebg.checked = Boolean(s.white_background);
    }

    state.activePresetId = preset.id;
    highlightPresets();
    updateControlOutputs();
    syncLineWeightControl();
    markSettingsChanged(40);
  }

  function renderPageSizes() {
    els.pageSizePills.replaceChildren();
    for (const ps of PAGE_SIZES) {
      const id = ps.id || ps.label;
      const w = ps.width ?? ps.width_mm;
      const h = ps.height ?? ps.height_mm;
      const unit = ps.unit || "mm";
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `size-pill${state.activePageSizeId === id ? " is-active" : ""}`;
      btn.dataset.sizeId = id;
      btn.textContent = ps.label || `${w}×${h} ${unit}`;
      btn.addEventListener("click", () => {
        els.fixedSize.checked = true;
        els.targetUnit.value = unit;
        els.targetUnit.dataset.prev = unit;
        els.targetWidth.value = String(w);
        els.targetHeight.value = String(h);
        state.activePageSizeId = id;
        highlightPageSizes();
        setTargetFieldsEnabled();
        markSettingsChanged(40);
      });
      els.pageSizePills.append(btn);
    }
  }

  function highlightPageSizes() {
    els.pageSizePills.querySelectorAll(".size-pill").forEach((btn) => {
      const active = els.fixedSize.checked && btn.dataset.sizeId === state.activePageSizeId;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", String(active));
    });
  }

  /* ---------- Line Weight Scope & Target Size ---------- */

  function targetDefaults(unit) {
    if (unit === "px") {
      const dpi = Number(els.targetDpi.value) || 96;
      return {
        width: Math.round((150 / 25.4) * dpi),
        height: Math.round((100 / 25.4) * dpi),
      };
    }
    return TARGET_DEFAULTS[unit] || TARGET_DEFAULTS.mm;
  }

  function unitToMm(value, unit, dpi) {
    if (unit === "px") return (value / dpi) * 25.4;
    return value * (UNIT_MM[unit] || 1);
  }

  function mmToUnit(valueMm, unit, dpi) {
    if (unit === "px") return (valueMm / 25.4) * dpi;
    return valueMm / (UNIT_MM[unit] || 1);
  }

  function syncLineWeightControl() {
    const item = activeItem();
    els.lineScopeItem.disabled = !item;
    if (!item && state.lineScope === "item") state.lineScope = "all";
    const useItem = state.lineScope === "item" && Boolean(item);
    const value = useItem
      ? (item.lineWeightOverride !== null ? item.lineWeightOverride : state.globalLineWeight)
      : state.globalLineWeight;

    els.lineScopeAll.classList.toggle("is-active", !useItem);
    els.lineScopeItem.classList.toggle("is-active", useItem);
    els.lineScopeAll.setAttribute("aria-pressed", String(!useItem));
    els.lineScopeItem.setAttribute("aria-pressed", String(useItem));
    els.lineWeight.value = String(value);
    els.lineWeightOut.textContent = lineWeightText(value);
    updateFill(els.lineWeight);

    const hasOverride = useItem && item.lineWeightOverride !== null;
    els.lineWeightReset.hidden = !hasOverride;
    if (useItem) {
      els.lineWeightHint.textContent = hasOverride
        ? t("lineWeightHintItemOverride", { name: item.file.name })
        : t("lineWeightHintItemInherit", { name: item.file.name });
    } else {
      const anyOverride = state.items.some((entry) => entry.lineWeightOverride !== null);
      els.lineWeightHint.textContent = anyOverride
        ? t("lineWeightHintGlobalWithOverrides")
        : t("lineWeightHint");
    }
  }

  function setTargetFieldsEnabled() {
    const enabled = els.fixedSize.checked;
    els.targetFields.classList.toggle("is-disabled", !enabled);
    [els.targetWidth, els.targetHeight, els.targetUnit, els.targetDpi, els.keepAspect].forEach((input) => {
      input.disabled = !enabled;
    });
    els.dpiField.hidden = !(enabled && els.targetUnit.value === "px");
    updateTargetLimits();
    highlightPageSizes();
  }

  function updateTargetLimits() {
    const unit = els.targetUnit.value;
    const dpi = Math.max(36, Number(els.targetDpi.value) || 96);
    let limits;
    if (unit === "px") {
      limits = {
        min: Math.ceil((1 / 25.4) * dpi),
        max: Math.floor((2000 / 25.4) * dpi),
        step: 1,
      };
    } else {
      limits = {
        mm: { min: 1, max: 2000, step: 1 },
        cm: { min: 0.1, max: 200, step: 0.1 },
        in: { min: 0.04, max: 78.7, step: 0.1 },
      }[unit] || { min: 1, max: 2000, step: 1 };
    }
    for (const input of [els.targetWidth, els.targetHeight]) {
      input.min = String(limits.min);
      input.max = String(limits.max);
      input.step = String(limits.step);
      if (Number(input.value) > limits.max) input.value = String(limits.max);
      if (Number(input.value) < limits.min) input.value = String(limits.min);
    }
  }

  /* ---------- Payload & Reset ---------- */

  function settingsPayload(item = null) {
    const unit = els.targetUnit.value;
    const defaults = targetDefaults(unit);

    const common = {
      mode: state.mode,
      white_background: els.whitebg.checked,
      target_enabled: els.fixedSize.checked ? "1" : "0",
      target_width: els.targetWidth.value || String(defaults.width),
      target_height: els.targetHeight.value || String(defaults.height),
      target_unit: unit,
      target_dpi: els.targetDpi.value || "96",
      target_mode: els.keepAspect.checked ? "fit" : "stretch",
    };

    if (state.mode === "color") {
      return {
        ...common,
        colormode: "color",
        hierarchical: els.hierarchical.value || "stacked",
        trace_mode: els.traceMode.value || "spline",
        filter_speckle: els.filterSpeckle.value,
        color_precision: els.colorPrecision.value,
        layer_difference: els.layerDifference.value,
        corner_threshold: els.cornerThreshold.value,
        length_threshold: String(DEFAULTS.color.lengthThreshold),
        splice_threshold: els.spliceThreshold.value,
        path_precision: els.pathPrecision.value,
      };
    }

    const lineWeight = item && item.lineWeightOverride !== null
      ? item.lineWeightOverride
      : state.globalLineWeight;

    return {
      ...common,
      threshold: els.threshold.value,
      turdsize: els.turdsize.value,
      alphamax: ((Number(els.corners.value) / 100) * 1.334).toFixed(3),
      opttolerance: (Number(els.optimize.value) / 100).toFixed(3),
      line_weight: String(lineWeight),
      color: els.color.value,
      invert: els.invert.checked,
      crop: els.crop.checked,
    };
  }

  function resetSettings(run = true) {
    els.threshold.value = String(state.autoThreshold ?? DEFAULTS.bw.threshold);
    els.turdsize.value = String(DEFAULTS.bw.turdsize);
    els.corners.value = String(DEFAULTS.bw.corners);
    els.optimize.value = String(DEFAULTS.bw.optimize);
    state.globalLineWeight = DEFAULTS.bw.lineWeight;
    state.lineScope = "all";
    els.lineWeight.value = String(DEFAULTS.bw.lineWeight);
    els.color.value = DEFAULTS.bw.color;
    els.invert.checked = DEFAULTS.bw.invert;
    els.crop.checked = DEFAULTS.bw.crop;

    els.colorPrecision.value = String(DEFAULTS.color.colorPrecision);
    els.filterSpeckle.value = String(DEFAULTS.color.filterSpeckle);
    els.layerDifference.value = String(DEFAULTS.color.layerDifference);
    els.cornerThreshold.value = String(DEFAULTS.color.cornerThreshold);
    els.spliceThreshold.value = String(DEFAULTS.color.spliceThreshold);
    els.pathPrecision.value = String(DEFAULTS.color.pathPrecision);
    els.traceMode.value = DEFAULTS.color.traceMode;
    els.hierarchical.value = DEFAULTS.color.hierarchical;

    els.whitebg.checked = DEFAULTS.shared.whitebg;
    els.fixedSize.checked = DEFAULTS.shared.fixedSize;
    els.targetWidth.value = String(DEFAULTS.shared.targetWidth);
    els.targetHeight.value = String(DEFAULTS.shared.targetHeight);
    els.targetUnit.value = DEFAULTS.shared.targetUnit;
    els.targetUnit.dataset.prev = DEFAULTS.shared.targetUnit;
    els.targetDpi.value = String(DEFAULTS.shared.targetDpi);
    els.keepAspect.checked = DEFAULTS.shared.keepAspect;

    state.pdfImportedMeta = null;
    els.pdfRefInfo.textContent = t("pdfRefDefault");
    state.thresholdTouched = false;
    state.activePresetId = null;
    state.activePageSizeId = null;

    for (const item of state.items) {
      if (item.lineWeightOverride !== null) {
        item.lineWeightOverride = null;
        item.rev += 1;
      }
    }

    highlightPresets();
    updateControlOutputs();
    setTargetFieldsEnabled();
    syncLineWeightControl();
    renderFileList();
    if (run && state.items.length) markSettingsChanged(40);
  }

  /* ---------- Queue, Prioritization & AbortController ---------- */

  function abortStaleActiveRequest() {
    if (!state.activeController) return;
    // Abort in-flight request if settings version changed or that specific item rev changed
    const reqItem = state.items.find((entry) => entry.key === state.activeRequestKey);
    const isStale = state.activeRequestVersion !== state.settingsVersion
      || !reqItem
      || reqItem.removed
      || reqItem.rev !== state.activeRequestRev;
    if (isStale) {
      try {
        state.activeController.abort("stale");
      } catch {
        state.activeController.abort();
      }
    }
  }

  function scheduleQueue(delay = 300) {
    if (!state.items.length) return;
    if (state.rateLimitUntil > Date.now()) return;
    window.clearTimeout(state.queueTimer);
    state.queueTimer = window.setTimeout(() => {
      state.queueTimer = null;
      processQueue();
    }, delay);
  }

  function isItemDirty(item) {
    return Boolean(item.dirty || item.version !== state.settingsVersion);
  }

  function markItemDirty(item, delay = 150) {
    item.rev += 1;
    item.dirty = true;
    item.retries = 0;
    if (item.status !== "processing") item.status = "pending";
    item.error = "";
    abortStaleActiveRequest();
    renderFileList();
    updateQueueInfo();
    updateDownloadControls();
    if (item.key === state.activeKey) updatePreview();
    scheduleQueue(delay);
  }

  function markSettingsChanged(delay = 300) {
    state.settingsVersion += 1;
    for (const item of state.items) {
      item.retries = 0;
      if (item.status === "done" || item.status === "error" || item.status === "pending") {
        item.status = "pending";
        item.error = "";
      }
    }
    abortStaleActiveRequest();
    renderFileList();
    updateQueueInfo();
    updateDownloadControls();
    if (activeItem()) updatePreview();
    scheduleQueue(delay);
  }

  function pickNextDirtyItem() {
    // Always prioritize the currently active item in the batch queue
    const active = activeItem();
    if (active && isItemDirty(active)) return active;
    return state.items.find((entry) => !entry.removed && isItemDirty(entry)) || null;
  }

  function updateQueueInfo() {
    if (!state.items.length) {
      els.queueInfo.textContent = "";
      return;
    }
    const done = state.items.filter((item) => item.status === "done" && !isItemDirty(item)).length;
    const errors = state.items.filter((item) => item.status === "error").length;
    const total = state.items.length;
    if (state.processing) {
      els.queueInfo.textContent = t("queueProcessing", { cur: Math.min(done + 1, total), total });
    } else if (state.items.some(isItemDirty)) {
      els.queueInfo.textContent = t("queuePending", { done, total });
    } else if (errors) {
      els.queueInfo.textContent = t("queueErrors", { done, total, errors });
    } else {
      els.queueInfo.textContent = t("queueDone", { done, total });
    }
  }

  function startRateLimitCooldown(retryAfterSec) {
    const seconds = Math.max(1, Math.min(120, Math.ceil(retryAfterSec || 5)));
    state.rateLimitUntil = Date.now() + seconds * 1000;
    window.clearInterval(state.rateLimitTimer);

    const tick = () => {
      const remaining = Math.ceil((state.rateLimitUntil - Date.now()) / 1000);
      if (remaining <= 0) {
        window.clearInterval(state.rateLimitTimer);
        state.rateLimitTimer = null;
        state.rateLimitUntil = 0;
        processQueue();
        return;
      }
      setStatus(t("statusRateLimit", { s: remaining }), "warn");
    };

    tick();
    state.rateLimitTimer = window.setInterval(tick, 1000);
  }

  function parseRetryAfter(headerVal) {
    if (!headerVal) return 5;
    const asNum = Number(headerVal);
    if (Number.isFinite(asNum) && asNum > 0) return asNum;
    const asDate = Date.parse(headerVal);
    if (!Number.isNaN(asDate)) {
      return Math.max(1, (asDate - Date.now()) / 1000);
    }
    return 5;
  }

  /* ---------- Preview, Split-Compare, Zoom & Pan ---------- */

  function updateTabs() {
    const hasVector = Boolean(activeItem()?.result);
    const tabs = [
      [els.tabVector, "vector"],
      [els.tabOriginal, "original"],
      [els.tabSplit, "split"],
    ];
    for (const [btn, view] of tabs) {
      const active = state.view === view;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", String(active));
      if (view === "split") {
        btn.disabled = !hasVector;
      }
    }
  }

  function setView(view) {
    state.view = view;
    updateTabs();
    updatePreview();
  }

  function syncSplitClip() {
    if (els.stage.dataset.view !== "split") {
      els.stage.style.removeProperty("--split-clip");
      return;
    }
    const stageRect = els.stage.getBoundingClientRect();
    const imgRect = els.vectorImg.getBoundingClientRect();
    if (!stageRect.width || !imgRect.width) {
      els.stage.style.setProperty("--split-clip", `${state.splitPos}%`);
      return;
    }
    const dividerX = stageRect.left + (state.splitPos / 100) * stageRect.width;
    const localPct = ((dividerX - imgRect.left) / imgRect.width) * 100;
    const clamped = Math.max(0, Math.min(100, localPct));
    els.stage.style.setProperty("--split-clip", `${clamped}%`);
  }

  function setSplitPosition(percent) {
    const clamped = Math.max(0, Math.min(100, percent));
    state.splitPos = clamped;
    els.stage.style.setProperty("--split", `${clamped}%`);
    els.splitHandle.setAttribute("aria-valuenow", String(Math.round(clamped)));
    syncSplitClip();
  }

  function applyStageTransform() {
    const isFit = state.zoom === "fit";
    const scale = isFit ? 1 : Number(state.zoom);
    if (isFit) {
      state.panX = 0;
      state.panY = 0;
    }
    els.stageCanvas.style.transform = `translate(${state.panX}px, ${state.panY}px) scale(${scale})`;
    els.stage.classList.toggle("is-pannable", !isFit && Boolean(activeItem()));

    els.zoomFitBtn.classList.toggle("is-active", isFit);
    els.zoom100Btn.classList.toggle("is-active", !isFit && Math.abs(scale - 1) < 0.01);
    els.zoom200Btn.classList.toggle("is-active", !isFit && Math.abs(scale - 2) < 0.01);
    syncSplitClip();
  }

  function setZoom(nextZoom) {
    if (nextZoom === "fit") {
      state.zoom = "fit";
      state.panX = 0;
      state.panY = 0;
    } else {
      const clamped = Math.max(0.5, Math.min(6, Math.round(nextZoom * 100) / 100));
      state.zoom = clamped;
    }
    applyStageTransform();
  }

  function stepZoom(direction) {
    const current = state.zoom === "fit" ? 1 : Number(state.zoom);
    const factor = direction > 0 ? 1.25 : 0.8;
    setZoom(current * factor);
  }

  function updateSpinner() {
    const item = activeItem();
    els.spinner.hidden = !(item?.status === "processing" || state.downloading || state.zipBusy);
  }

  function resetPreview() {
    els.emptyState.hidden = false;
    els.stageViewport.hidden = true;
    els.splitOverlay.hidden = true;
    els.originalImg.hidden = true;
    els.vectorImg.hidden = true;
    els.originalImg.removeAttribute("src");
    els.vectorImg.removeAttribute("src");
    els.originalImg.removeAttribute("data-key");
    els.vectorImg.removeAttribute("data-job-id");
    els.meta.hidden = true;
    els.activeFile.textContent = t("noFileSelected");
    els.activeFile.removeAttribute("title");
    if (state.rateLimitUntil <= Date.now()) {
      setStatus(t("statusReady"), "idle");
    }
    els.spinner.hidden = true;
    applyStageTransform();
  }

  function updatePreview() {
    const item = activeItem();
    if (!item) {
      resetPreview();
      syncFormatOptions();
      updateDownloadControls();
      return;
    }

    els.emptyState.hidden = true;
    els.stageViewport.hidden = false;

    const overrideLabel = item.lineWeightOverride !== null && state.mode === "bw"
      ? ` · ${t("lineOverrideTag", { val: lineWeightText(item.lineWeightOverride) })}`
      : "";
    els.activeFile.textContent = `${item.file.name}${overrideLabel}`;
    els.activeFile.title = item.file.name;

    if (els.originalImg.dataset.key !== String(item.key)) {
      els.originalImg.src = item.originalUrl;
      els.originalImg.dataset.key = String(item.key);
    }

    const hasVector = Boolean(item.jobId && item.result);
    if (hasVector) {
      if (els.vectorImg.dataset.jobId !== item.jobId) {
        els.vectorImg.src = `${item.result.preview_url}?v=${item.jobId}`;
        els.vectorImg.dataset.jobId = item.jobId;
      }
    } else {
      els.vectorImg.removeAttribute("src");
      els.vectorImg.removeAttribute("data-job-id");
    }

    const effectiveView = hasVector ? state.view : "original";
    els.stage.dataset.view = effectiveView;

    if (effectiveView === "split" && hasVector) {
      els.originalImg.hidden = false;
      els.vectorImg.hidden = false;
      els.splitOverlay.hidden = false;
      setSplitPosition(state.splitPos);
    } else if (effectiveView === "vector" && hasVector) {
      els.originalImg.hidden = true;
      els.vectorImg.hidden = false;
      els.splitOverlay.hidden = true;
    } else {
      els.originalImg.hidden = false;
      els.vectorImg.hidden = true;
      els.splitOverlay.hidden = true;
    }

    if (item.result) {
      els.meta.hidden = false;
      const resultMode = item.result.mode || item.result.engine || item.resultMode || state.mode;
      const isColorResult = resultMode === "color" || resultMode === "vtracer";
      els.metaEngine.textContent = isColorResult ? t("metaEngineColor") : t("metaEngineBw");

      const notes = [];
      if (item.result.cropped) notes.push(t("metaCropped"));
      if (item.result.resized) notes.push(t("metaResized"));

      if (item.result.target_width && item.result.target_height) {
        const targetUnit = item.result.target_unit || "";
        const dpi = item.result.target_dpi ? ` @ ${item.result.target_dpi} dpi` : "";
        els.metaDims.textContent = `${item.result.target_width} × ${item.result.target_height} ${targetUnit}${dpi} (${t("metaTargetSuffix")})`;
        els.metaTarget.hidden = false;
        els.metaTarget.textContent = `${t("metaSourcePrefix")} ${formatNumber(item.result.input_width)} × ${formatNumber(item.result.input_height)} px${notes.length ? ` (${notes.join(", ")})` : ""}`;
      } else {
        els.metaDims.textContent = `${formatNumber(item.result.width)} × ${formatNumber(item.result.height)} px${notes.length ? ` (${notes.join(", ")})` : ""}`;
        els.metaTarget.hidden = true;
      }

      const paths = Number(item.result.paths) || 0;
      els.metaPaths.textContent = `${formatNumber(paths)} ${paths === 1 ? t("metaPathSingular") : t("metaPathPlural")}`;
      els.metaSize.textContent = formatBytes(item.result.svg_bytes);
    } else {
      els.meta.hidden = true;
    }

    if (state.rateLimitUntil <= Date.now()) {
      if (item.status === "processing") {
        setStatus(t("statusVectorizing"), "busy");
      } else if (isItemDirty(item)) {
        setStatus(t("statusUpdating"), "busy");
      } else if (item.status === "error") {
        setStatus(item.error || t("statusFailed"), "error");
      } else if (item.status === "done" && item.result) {
        const zeroPaths = Number(item.result.paths) === 0;
        setStatus(zeroPaths ? t("statusNoPaths") : t("statusDone"), zeroPaths ? "warn" : "done");
      } else {
        setStatus(t("statusWaiting"), "idle");
      }
    }

    updateTabs();
    applyStageTransform();
    updateSpinner();
    syncFormatOptions();
    updateDownloadControls();
  }

  function setActiveKey(key) {
    const item = state.items.find((entry) => entry.key === key);
    if (!item) return;
    state.activeKey = key;
    state.manualView = false;
    state.view = item.result ? (state.view === "split" ? "split" : "vector") : "original";
    setZoom("fit");
    updateTabs();
    syncLineWeightControl();
    renderFileList();
    updatePreview();
    if (isItemDirty(item)) {
      scheduleQueue(60);
    }
  }

  /* ---------- File List ---------- */

  function stateLabel(item) {
    if (item.status === "processing") return t("stateProcessing");
    if (isItemDirty(item)) return item.result ? t("stateUpdating") : t("statePending");
    if (item.status === "done") return t("stateDone");
    if (item.status === "error") return t("stateError");
    return t("statePending");
  }

  function renderFileList() {
    const focused = document.activeElement;
    const focusRow = focused?.closest?.(".file-row");
    const focusKey = focusRow?.dataset.key;
    const focusRemove = focused?.classList?.contains("file-remove");
    const scrollTop = els.fileList.scrollTop;

    els.fileList.replaceChildren();
    const hasItems = state.items.length > 0;
    els.fileList.hidden = !hasItems;
    els.listFooter.hidden = !hasItems;
    els.clearAll.hidden = !hasItems;
    els.dropzone.classList.toggle("has-files", hasItems);
    els.dropTitle.textContent = hasItems ? t("dropTitleMore") : t("dropTitle");

    if (hasItems) {
      let totalBytes = 0;
      for (const item of state.items) {
        totalBytes += item.file.size;
        const li = document.createElement("li");
        li.className = `file-row${item.key === state.activeKey ? " is-active" : ""}`;
        li.dataset.key = String(item.key);

        const select = document.createElement("button");
        select.type = "button";
        select.className = "file-select";
        select.setAttribute("aria-pressed", String(item.key === state.activeKey));
        select.title = item.error || item.file.name;

        const thumb = document.createElement("span");
        thumb.className = "file-thumb file-type";
        const extension = item.file.name.includes(".")
          ? item.file.name.split(".").pop().slice(0, 4).toUpperCase()
          : "IMG";
        thumb.textContent = extension;
        thumb.setAttribute("aria-hidden", "true");

        const details = document.createElement("span");
        details.className = "file-details";
        const name = document.createElement("span");
        name.className = "file-name";
        name.textContent = item.file.name;
        const sub = document.createElement("span");
        sub.className = "file-sub";
        sub.append(document.createTextNode(formatBytes(item.file.size)));

        if (item.lineWeightOverride !== null) {
          const badge = document.createElement("span");
          badge.className = "override-badge";
          badge.textContent = t("lineOverrideTag", { val: lineWeightText(item.lineWeightOverride) });
          sub.append(badge);
        }
        details.append(name, sub);

        const stateEl = document.createElement("span");
        stateEl.className = "file-state";
        stateEl.dataset.state = item.status === "processing"
          ? "processing"
          : (isItemDirty(item) ? "pending" : item.status);
        const dot = document.createElement("span");
        dot.className = "state-dot";
        dot.setAttribute("aria-hidden", "true");
        stateEl.append(dot, document.createTextNode(stateLabel(item)));

        select.append(thumb, details, stateEl);
        select.addEventListener("click", () => setActiveKey(item.key));

        const remove = document.createElement("button");
        remove.type = "button";
        remove.className = "file-remove";
        remove.textContent = "×";
        remove.setAttribute("aria-label", t("removeAria", { name: item.file.name }));
        remove.title = t("removeTitle");
        remove.addEventListener("click", (event) => {
          event.stopPropagation();
          removeItem(item.key);
        });

        li.append(select, remove);
        els.fileList.append(li);
      }
      els.listSummary.textContent = state.items.length === 1
        ? t("summarySingle", { size: formatBytes(totalBytes) })
        : t("summaryPlural", { n: state.items.length, size: formatBytes(totalBytes) });
    }

    updateQueueInfo();

    els.fileList.scrollTop = scrollTop;
    if (focusKey) {
      const row = els.fileList.querySelector(`.file-row[data-key="${focusKey}"]`);
      const target = focusRemove ? row?.querySelector(".file-remove") : row?.querySelector(".file-select");
      target?.focus();
    }
  }

  /* ---------- File Intake ---------- */

  function looksLikeImage(file) {
    const mime = (file.type || "").toLowerCase();
    if (mime) return /^image\/(png|jpe?g|webp|bmp|tiff?|gif)$/.test(mime);
    return /\.(png|jpe?g|webp|bmp|tiff?|gif)$/i.test(file.name);
  }

  async function acceptFiles(fileList) {
    const incoming = Array.from(fileList || []);
    if (!incoming.length) return;
    const intake = ++state.intakeToken;

    let totalBytes = state.items.reduce((sum, item) => sum + item.file.size, 0);
    const rejected = [];
    const accepted = [];

    for (const file of incoming) {
      if (state.items.length + accepted.length >= CONFIG.max_batch_items) {
        rejected.push(t("rejectMaxFiles", { n: CONFIG.max_batch_items }));
        break;
      }
      if (!looksLikeImage(file)) {
        rejected.push(t("rejectUnsupported", { name: file.name }));
        continue;
      }
      if (file.size > CONFIG.max_upload_bytes) {
        rejected.push(t("rejectTooLarge", { name: file.name, max: formatBytes(CONFIG.max_upload_bytes) }));
        continue;
      }
      if (totalBytes + file.size > CONFIG.max_batch_total_bytes) {
        rejected.push(t("rejectTotalTooLarge", { max: formatBytes(CONFIG.max_batch_total_bytes) }));
        break;
      }
      accepted.push(file);
      totalBytes += file.size;
    }

    if (!accepted.length) {
      setStatus(rejected[0] || t("rejectNoneValid"), "error");
      return;
    }

    const wasEmpty = state.items.length === 0;
    let firstNewKey = null;

    for (const file of accepted) {
      const item = {
        key: state.nextKey++,
        file,
        originalUrl: URL.createObjectURL(file),
        jobId: null,
        result: null,
        resultMode: null,
        status: "pending",
        error: "",
        version: -1,
        rev: 0,
        dirty: false,
        retries: 0,
        lineWeightOverride: null,
        removed: false,
      };
      state.items.push(item);
      if (firstNewKey === null) firstNewKey = item.key;
    }

    if (!state.activeKey) {
      state.activeKey = firstNewKey;
      state.manualView = false;
      state.view = "original";
    }

    updateTabs();
    syncLineWeightControl();
    renderFileList();
    updatePreview();

    const shouldAutoThreshold = state.mode === "bw"
      && !state.thresholdTouched
      && (wasEmpty || state.autoThreshold === null);

    if (shouldAutoThreshold) {
      setStatus(t("statusPreparing"), "busy");
      const otsu = await computeAutoThreshold(accepted[0]);
      if (intake !== state.intakeToken || !state.items.length) return;
      if (otsu !== null && !state.thresholdTouched) {
        state.autoThreshold = otsu;
        els.threshold.value = String(otsu);
        updateControlOutputs();
        markSettingsChanged(60);
        return;
      }
    }

    if (rejected.length) {
      setStatus(t("addedWithReject", { n: accepted.length, reason: rejected[0] }), "warn");
    }
    scheduleQueue(60);
  }

  function removeItem(key) {
    const index = state.items.findIndex((item) => item.key === key);
    if (index < 0) return;
    const focusedInList = els.fileList.contains(document.activeElement);
    const item = state.items[index];
    item.removed = true;
    abortStaleActiveRequest();
    discardJob(item.jobId);
    URL.revokeObjectURL(item.originalUrl);
    state.items.splice(index, 1);

    if (state.activeKey === key) {
      const next = state.items[Math.min(index, state.items.length - 1)] || null;
      state.activeKey = next ? next.key : null;
      state.manualView = false;
      state.view = next?.result ? "vector" : "original";
      setZoom("fit");
      updateTabs();
    }

    renderFileList();
    updatePreview();
    syncLineWeightControl();
    if (!state.items.length) setStatus(t("statusReady"), "idle");
    if (focusedInList) {
      const row = state.activeKey
        ? els.fileList.querySelector(`.file-row[data-key="${state.activeKey}"]`)
        : null;
      (row?.querySelector(".file-select") || els.dropzone).focus();
    }
  }

  function clearAllFiles() {
    if (!state.items.length) return;
    if (!window.confirm(t("confirmClearAll"))) return;
    const focusedInside = els.fileList.contains(document.activeElement)
      || document.activeElement === els.clearAll;

    for (const item of state.items) {
      item.removed = true;
      discardJob(item.jobId);
      URL.revokeObjectURL(item.originalUrl);
    }
    abortStaleActiveRequest();
    state.items = [];
    state.activeKey = null;
    state.manualView = false;
    state.view = "vector";
    state.lineScope = "all";
    setZoom("fit");
    updateTabs();
    renderFileList();
    resetPreview();
    syncLineWeightControl();
    if (focusedInside) els.dropzone.focus();
  }

  /* ---------- Otsu Auto-Threshold ---------- */

  function computeAutoThreshold(file) {
    return new Promise((resolve) => {
      const url = URL.createObjectURL(file);
      const image = new Image();

      image.onload = () => {
        URL.revokeObjectURL(url);
        try {
          const maxSide = 480;
          const scale = Math.min(1, maxSide / Math.max(image.naturalWidth, image.naturalHeight));
          const width = Math.max(1, Math.round(image.naturalWidth * scale));
          const height = Math.max(1, Math.round(image.naturalHeight * scale));
          const canvas = document.createElement("canvas");
          canvas.width = width;
          canvas.height = height;
          const ctx = canvas.getContext("2d", { willReadFrequently: true });
          ctx.fillStyle = "#ffffff";
          ctx.fillRect(0, 0, width, height);
          ctx.drawImage(image, 0, 0, width, height);

          const data = ctx.getImageData(0, 0, width, height).data;
          const histogram = new Array(256).fill(0);
          for (let i = 0; i < data.length; i += 4) {
            const lum = Math.round(0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2]);
            histogram[lum] += 1;
          }

          const total = width * height;
          let sum = 0;
          for (let i = 0; i < 256; i += 1) sum += i * histogram[i];

          let sumB = 0;
          let weightB = 0;
          let best = 0;
          let bestVariance = -1;

          for (let tIdx = 0; tIdx < 256; tIdx += 1) {
            weightB += histogram[tIdx];
            if (weightB === 0) continue;
            const weightF = total - weightB;
            if (weightF === 0) break;
            sumB += tIdx * histogram[tIdx];
            const meanB = sumB / weightB;
            const meanF = (sum - sumB) / weightF;
            const variance = weightB * weightF * (meanB - meanF) * (meanB - meanF);
            if (variance > bestVariance) {
              bestVariance = variance;
              best = tIdx;
            }
          }

          const percent = Math.round((best / 255) * 100);
          resolve(Math.max(20, Math.min(80, percent)));
        } catch {
          resolve(null);
        }
      };

      image.onerror = () => {
        URL.revokeObjectURL(url);
        resolve(null);
      };

      image.src = url;
    });
  }

  /* ---------- Vectorize API & Queue Worker ---------- */

  function discardJob(jobId) {
    if (!jobId) return;
    fetch(`/api/jobs/${jobId}`, { method: "DELETE" }).catch(() => {});
  }

  async function postVectorize(item, version, rev) {
    const payload = settingsPayload(item);
    const body = new FormData();
    body.append("file", item.file, item.file.name);
    Object.entries(payload).forEach(([key, value]) => body.append(key, String(value)));

    const controller = new AbortController();
    state.activeController = controller;
    state.activeRequestKey = item.key;
    state.activeRequestVersion = version;
    state.activeRequestRev = rev;

    let timedOut = false;
    const timer = window.setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, 180000);

    try {
      const response = await fetch("/api/vectorize", { method: "POST", body, signal: controller.signal });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        const error = new Error(data.error || `HTTP ${response.status}`);
        error.status = response.status;
        if (response.status === 429) {
          error.retryAfter = parseRetryAfter(response.headers.get("Retry-After"));
        }
        throw error;
      }
      return { data, sentMode: payload.mode };
    } catch (error) {
      if (error.name === "AbortError") {
        if (timedOut) {
          throw new Error(t("statusTimeout"));
        }
        const staleErr = new Error("Aborted");
        staleErr.stale = true;
        throw staleErr;
      }
      throw error;
    } finally {
      window.clearTimeout(timer);
      if (state.activeController === controller) {
        state.activeController = null;
        state.activeRequestKey = null;
      }
    }
  }

  async function processItem(item, version, rev) {
    item.status = "processing";
    item.error = "";
    renderFileList();
    if (item.key === state.activeKey) updatePreview();

    const { data, sentMode } = await postVectorize(item, version, rev);

    if (item.removed || !state.items.includes(item)) {
      discardJob(data.id);
      return;
    }
    if (version !== state.settingsVersion || rev !== item.rev) {
      discardJob(data.id);
      item.status = "pending";
      item.dirty = true;
      return;
    }

    const previousJob = item.jobId;
    item.jobId = data.id;
    item.result = data;
    item.resultMode = data.mode || sentMode;
    item.version = version;
    item.dirty = false;
    item.retries = 0;
    item.status = "done";
    if (previousJob && previousJob !== data.id) discardJob(previousJob);

    if (item.key === state.activeKey) {
      if (!state.manualView) state.view = "vector";
      updateTabs();
    }
  }

  async function processQueue() {
    if (state.processing || !state.items.length) return;
    if (state.rateLimitUntil > Date.now()) return;

    const item = pickNextDirtyItem();
    if (!item) {
      renderFileList();
      updatePreview();
      return;
    }

    state.processing = true;
    const version = state.settingsVersion;
    const rev = item.rev;
    updateQueueInfo();

    try {
      await processItem(item, version, rev);
    } catch (error) {
      const settingsChanged = Boolean(error.stale) || rev !== item.rev || version !== state.settingsVersion;
      if (settingsChanged) {
        item.status = "pending";
        item.dirty = true;
      } else if (error.status === 429) {
        item.status = "pending";
        item.dirty = true;
        item.error = "";
        startRateLimitCooldown(error.retryAfter || 5);
      } else {
        const transient = error instanceof TypeError || error.status === 502 || error.status === 503;
        if (transient && item.retries < 3) {
          item.retries += 1;
          item.status = "pending";
          item.dirty = true;
          item.error = "";
          state.nextQueueDelay = 1200 * item.retries;
        } else {
          item.status = "error";
          item.error = error instanceof TypeError
            ? t("statusOffline")
            : (error.message || t("statusFailed"));
          item.version = version;
          item.dirty = false;
          item.retries = 0;
        }
      }
    } finally {
      state.processing = false;
      const delay = state.nextQueueDelay;
      state.nextQueueDelay = 0;
      renderFileList();
      updatePreview();
      if (state.rateLimitUntil <= Date.now() && state.queueTimer === null && pickNextDirtyItem()) {
        if (delay > 0) {
          scheduleQueue(delay);
        } else {
          window.setTimeout(processQueue, 0);
        }
      } else {
        updateQueueInfo();
      }
    }
  }

  /* ---------- Export Format & Downloads ---------- */

  function isActiveColorMode() {
    const item = activeItem();
    if (item && item.status === "done" && item.result && !isItemDirty(item)) {
      const m = item.result.mode || item.result.engine || item.resultMode;
      if (m) return m === "color" || m === "vtracer";
    }
    return state.mode === "color";
  }

  function syncFormatOptions() {
    const colorOnly = isActiveColorMode();
    for (const opt of Array.from(els.format.options)) {
      if (opt.value !== "svg") {
        opt.disabled = colorOnly;
      }
    }
    if (colorOnly && els.format.value !== "svg") {
      els.format.value = "svg";
    }
    els.formatHint.hidden = !colorOnly;
  }

  function updateDownloadLink() {
    const item = activeItem();
    if (!item || !item.jobId) return;
    els.downloadBtn.href = `/api/jobs/${item.jobId}/download/${els.format.value}`;
  }

  function updateDownloadControls() {
    const item = activeItem();
    const canDownload = Boolean(
      item
      && item.jobId
      && item.status === "done"
      && !isItemDirty(item)
      && !state.downloading
    );
    if (canDownload) {
      els.downloadBtn.classList.remove("is-disabled");
      els.downloadBtn.setAttribute("aria-disabled", "false");
      updateDownloadLink();
    } else {
      els.downloadBtn.classList.add("is-disabled");
      els.downloadBtn.setAttribute("aria-disabled", "true");
      els.downloadBtn.removeAttribute("href");
    }

    const doneCount = state.items.filter(
      (entry) => entry.status === "done" && entry.jobId && !isItemDirty(entry)
    ).length;
    const totalCount = state.items.length;
    const allDone = totalCount > 0 && doneCount === totalCount;
    const zipEnabled = doneCount > 0 && !state.zipBusy && !state.downloading;
    els.zipBtn.disabled = !zipEnabled;
    els.zipBtn.classList.toggle("is-disabled", !zipEnabled);
    els.zipBtn.setAttribute("aria-disabled", String(!zipEnabled));

    if (!totalCount) {
      els.zipBtn.textContent = t("zipBtnEmpty");
      els.zipBtn.title = t("zipBtnEmptyTitle");
    } else if (allDone) {
      els.zipBtn.textContent = t("zipBtnAll", { n: totalCount });
      els.zipBtn.title = t("zipBtnAllTitle", { n: totalCount, fmt: els.format.value.toUpperCase() });
    } else {
      els.zipBtn.textContent = t("zipBtnPartial", { done: doneCount, total: totalCount });
      els.zipBtn.title = t("zipBtnPartialTitle", { done: doneCount, total: totalCount });
    }
  }

  function triggerDownload(blob, filename) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1500);
  }

  async function downloadActive() {
    const item = activeItem();
    if (!item || !item.jobId || item.status !== "done" || state.downloading) return;

    const format = els.format.value;
    const stem = item.file.name.replace(/\.[^.]+$/, "") || "vektor";
    state.downloading = true;
    updateDownloadControls();
    setStatus(t("downloadPreparing", { fmt: format.toUpperCase() }), "busy");
    updateSpinner();

    try {
      const response = await fetch(`/api/jobs/${item.jobId}/download/${format}`);
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.error || `HTTP ${response.status}`);
      }
      triggerDownload(await response.blob(), `${stem}.${format}`);
      if (!state.processing) setStatus(t("downloadStarted"), "done");
    } catch (error) {
      const message = error instanceof TypeError
        ? t("statusOffline")
        : (error.message || t("downloadFailed"));
      if (!state.processing) setStatus(message, "error");
    } finally {
      state.downloading = false;
      updateDownloadControls();
      updateSpinner();
    }
  }

  async function downloadZip() {
    const items = state.items.filter((item) => item.status === "done" && item.jobId && !isItemDirty(item));
    if (!items.length || state.zipBusy) return;

    const format = els.format.value;
    state.zipBusy = true;
    updateDownloadControls();
    setStatus(
      t("zipPreparing", {
        n: items.length,
        unit: items.length === 1 ? t("zipImageSingular") : t("zipImagePlural"),
      }),
      "busy"
    );
    updateSpinner();

    try {
      const response = await fetch("/api/batch/download", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ids: items.map((item) => item.jobId), format }),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.error || `HTTP ${response.status}`);
      }
      triggerDownload(await response.blob(), `vektorstudio-${format}.zip`);
      if (!state.processing) setStatus(t("zipStarted"), "done");
    } catch (error) {
      const message = error instanceof TypeError
        ? t("statusOffline")
        : (error.message || t("zipFailed"));
      if (!state.processing) setStatus(message, "error");
    } finally {
      state.zipBusy = false;
      updateDownloadControls();
      updateSpinner();
    }
  }

  async function importPdfSize(file) {
    if (!file || state.pdfBusy) return;
    state.pdfBusy = true;
    els.pdfRefBtn.disabled = true;
    els.pdfRefInfo.textContent = t("pdfReading");
    setStatus(t("pdfReading"), "busy");

    try {
      const body = new FormData();
      body.append("file", file, file.name);
      const response = await fetch("/api/pdf-size", { method: "POST", body });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.error || `HTTP ${response.status}`);
      }

      els.fixedSize.checked = true;
      els.targetUnit.value = "mm";
      els.targetUnit.dataset.prev = "mm";
      els.targetWidth.value = String(data.width_mm);
      els.targetHeight.value = String(data.height_mm);
      els.keepAspect.checked = true;
      state.activePageSizeId = null;
      state.pdfImportedMeta = {
        width_mm: data.width_mm,
        height_mm: data.height_mm,
        pages: data.pages || 0,
      };
      setTargetFieldsEnabled();
      els.pdfRefInfo.textContent = data.pages
        ? t("pdfImportedPages", {
          w: data.width_mm,
          h: data.height_mm,
          n: data.pages,
          unit: data.pages === 1 ? t("pageSingular") : t("pagePlural"),
        })
        : t("pdfImported", { w: data.width_mm, h: data.height_mm });
      markSettingsChanged(40);
      if (!state.processing) setStatus(t("pdfImported", { w: data.width_mm, h: data.height_mm }), "done");
    } catch (error) {
      const message = error instanceof TypeError
        ? t("statusOffline")
        : (error.message || t("pdfError"));
      els.pdfRefInfo.textContent = message;
      setStatus(message, "error");
    } finally {
      state.pdfBusy = false;
      els.pdfRefBtn.disabled = !CONFIG.pdfinfo_available;
    }
  }

  /* ---------- Interactive Split-Compare & Stage Pan/Zoom ---------- */

  function bindSplitSlider() {
    let dragging = false;

    const updateFromClientX = (clientX) => {
      const rect = els.stage.getBoundingClientRect();
      if (!rect.width) return;
      const pct = ((clientX - rect.left) / rect.width) * 100;
      setSplitPosition(pct);
    };

    els.splitHandle.addEventListener("pointerdown", (event) => {
      event.preventDefault();
      event.stopPropagation();
      dragging = true;
      els.splitHandle.classList.add("is-dragging");
      els.splitHandle.setPointerCapture(event.pointerId);
      updateFromClientX(event.clientX);
    });

    els.splitHandle.addEventListener("pointermove", (event) => {
      if (!dragging) return;
      updateFromClientX(event.clientX);
    });

    const endDrag = (event) => {
      if (!dragging) return;
      dragging = false;
      els.splitHandle.classList.remove("is-dragging");
      if (els.splitHandle.hasPointerCapture(event.pointerId)) {
        els.splitHandle.releasePointerCapture(event.pointerId);
      }
    };

    els.splitHandle.addEventListener("pointerup", endDrag);
    els.splitHandle.addEventListener("pointercancel", endDrag);

    els.splitHandle.addEventListener("keydown", (event) => {
      const step = event.shiftKey ? 10 : 2;
      if (event.key === "ArrowLeft") {
        event.preventDefault();
        setSplitPosition(state.splitPos - step);
      } else if (event.key === "ArrowRight") {
        event.preventDefault();
        setSplitPosition(state.splitPos + step);
      } else if (event.key === "Home") {
        event.preventDefault();
        setSplitPosition(0);
      } else if (event.key === "End") {
        event.preventDefault();
        setSplitPosition(100);
      }
    });
  }

  function bindStageZoomPan() {
    let panning = false;
    let startX = 0;
    let startY = 0;
    let originX = 0;
    let originY = 0;

    els.stage.addEventListener("wheel", (event) => {
      if (!activeItem()) return;
      event.preventDefault();
      stepZoom(event.deltaY < 0 ? 1 : -1);
    }, { passive: false });

    els.stage.addEventListener("dblclick", () => {
      if (!activeItem()) return;
      setZoom(state.zoom === "fit" ? 2 : "fit");
    });

    els.stage.addEventListener("pointerdown", (event) => {
      if (!activeItem() || state.zoom === "fit") return;
      if (event.target.closest("#splitHandle")) return;
      panning = true;
      startX = event.clientX;
      startY = event.clientY;
      originX = state.panX;
      originY = state.panY;
      els.stage.classList.add("is-panning");
      els.stage.setPointerCapture(event.pointerId);
    });

    els.stage.addEventListener("pointermove", (event) => {
      if (!panning) return;
      state.panX = originX + (event.clientX - startX);
      state.panY = originY + (event.clientY - startY);
      applyStageTransform();
    });

    const endPan = (event) => {
      if (!panning) return;
      panning = false;
      els.stage.classList.remove("is-panning");
      if (els.stage.hasPointerCapture(event.pointerId)) {
        els.stage.releasePointerCapture(event.pointerId);
      }
    };

    els.stage.addEventListener("pointerup", endPan);
    els.stage.addEventListener("pointercancel", endPan);
  }

  /* ---------- Event Listeners ---------- */

  // Header controls
  els.langEn.addEventListener("click", () => setLanguage("en"));
  els.langDe.addEventListener("click", () => setLanguage("de"));
  els.themeLight.addEventListener("click", () => applyTheme("light"));
  els.themeSystem.addEventListener("click", () => applyTheme("system"));
  els.themeDark.addEventListener("click", () => applyTheme("dark"));

  // Engine mode switcher
  els.modeBwBtn.addEventListener("click", () => setMode("bw", true));
  els.modeColorBtn.addEventListener("click", () => setMode("color", true));

  // Upload & clipboard
  els.dropzone.addEventListener("click", () => els.fileInput.click());
  els.dropzone.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      els.fileInput.click();
    }
  });

  els.fileInput.addEventListener("change", () => {
    const files = Array.from(els.fileInput.files || []);
    els.fileInput.value = "";
    if (files.length) acceptFiles(files);
  });

  ["dragenter", "dragover"].forEach((name) => {
    els.dropzone.addEventListener(name, (event) => {
      event.preventDefault();
      els.dropzone.classList.add("is-dragging");
    });
  });

  ["dragleave", "dragend"].forEach((name) => {
    els.dropzone.addEventListener(name, () => {
      els.dropzone.classList.remove("is-dragging");
    });
  });

  els.dropzone.addEventListener("drop", (event) => {
    event.preventDefault();
    event.stopPropagation();
    els.dropzone.classList.remove("is-dragging");
    const files = event.dataTransfer?.files;
    if (files?.length) acceptFiles(files);
  });

  window.addEventListener("dragover", (event) => event.preventDefault());
  window.addEventListener("drop", (event) => {
    event.preventDefault();
    const files = event.dataTransfer?.files;
    if (files?.length) acceptFiles(files);
  });

  document.addEventListener("paste", (event) => {
    const items = event.clipboardData?.items;
    if (!items) return;
    const files = [];
    for (const item of items) {
      if (item.type?.startsWith("image/")) {
        const file = item.getAsFile();
        if (file) files.push(file);
      }
    }
    if (files.length) {
      event.preventDefault();
      acceptFiles(files);
    }
  });

  els.clearAll.addEventListener("click", clearAllFiles);

  // Sliders (300ms debounce)
  const rangeSliders = [
    els.threshold,
    els.turdsize,
    els.corners,
    els.optimize,
    els.colorPrecision,
    els.filterSpeckle,
    els.layerDifference,
    els.cornerThreshold,
    els.spliceThreshold,
    els.pathPrecision,
  ];
  rangeSliders.forEach((input) => {
    input.addEventListener("input", () => {
      if (input === els.threshold) state.thresholdTouched = true;
      state.activePresetId = null;
      highlightPresets();
      updateControlOutputs();
      markSettingsChanged(300);
    });
  });

  // Line weight slider & scope
  els.lineWeight.addEventListener("input", () => {
    const value = Number(els.lineWeight.value);
    els.lineWeightOut.textContent = lineWeightText(value);
    updateFill(els.lineWeight);
    state.activePresetId = null;
    highlightPresets();
    if (state.lineScope === "item") {
      const item = activeItem();
      if (!item) {
        state.lineScope = "all";
        syncLineWeightControl();
        return;
      }
      item.lineWeightOverride = value;
      markItemDirty(item, 250);
      syncLineWeightControl();
    } else {
      state.globalLineWeight = value;
      markSettingsChanged(300);
    }
  });

  els.lineScopeAll.addEventListener("click", () => {
    state.lineScope = "all";
    syncLineWeightControl();
  });

  els.lineScopeItem.addEventListener("click", () => {
    if (!activeItem()) return;
    state.lineScope = "item";
    syncLineWeightControl();
  });

  els.lineWeightReset.addEventListener("click", () => {
    const item = activeItem();
    if (!item || item.lineWeightOverride === null) return;
    item.lineWeightOverride = null;
    markItemDirty(item, 40);
    syncLineWeightControl();
    els.lineScopeItem.focus();
  });

  // Color picker & toggles (immediate 40ms)
  els.color.addEventListener("input", () => {
    els.colorOut.textContent = els.color.value;
    markSettingsChanged(200);
  });

  [els.invert, els.crop, els.whitebg, els.traceMode, els.hierarchical].forEach((input) => {
    input.addEventListener("change", () => {
      state.activePresetId = null;
      highlightPresets();
      markSettingsChanged(40);
    });
  });

  // Fixed export size
  els.fixedSize.addEventListener("change", () => {
    setTargetFieldsEnabled();
    markSettingsChanged(40);
  });

  [els.targetWidth, els.targetHeight].forEach((input) => {
    input.addEventListener("input", () => {
      state.activePageSizeId = null;
      highlightPageSizes();
      const value = Number(input.value);
      if (Number.isFinite(value) && value > 0) markSettingsChanged(300);
    });
    input.addEventListener("change", () => {
      let value = Number(input.value);
      const unit = els.targetUnit.value;
      const defaults = targetDefaults(unit);
      const fallback = input === els.targetWidth ? defaults.width : defaults.height;
      if (!Number.isFinite(value) || value <= 0) value = fallback;
      value = Math.max(Number(input.min) || 0.1, Math.min(Number(input.max) || 2000, value));
      input.value = String(value);
      markSettingsChanged(40);
    });
  });

  els.keepAspect.addEventListener("change", () => markSettingsChanged(40));

  els.targetDpi.addEventListener("input", () => {
    if (els.targetUnit.value === "px") {
      updateTargetLimits();
      markSettingsChanged(300);
    }
  });

  els.targetUnit.addEventListener("change", () => {
    const prev = els.targetUnit.dataset.prev || "mm";
    const next = els.targetUnit.value;
    const dpi = Math.max(36, Number(els.targetDpi.value) || 96);
    if (prev !== next) {
      const width = Number(els.targetWidth.value);
      const height = Number(els.targetHeight.value);
      if (Number.isFinite(width) && width > 0) {
        els.targetWidth.value = String(Math.round(mmToUnit(unitToMm(width, prev, dpi), next, dpi) * 100) / 100);
      }
      if (Number.isFinite(height) && height > 0) {
        els.targetHeight.value = String(Math.round(mmToUnit(unitToMm(height, prev, dpi), next, dpi) * 100) / 100);
      }
    }
    els.targetUnit.dataset.prev = next;
    state.activePageSizeId = null;
    setTargetFieldsEnabled();
    markSettingsChanged(40);
  });

  els.pdfRefBtn.addEventListener("click", () => els.pdfRefInput.click());
  els.pdfRefInput.addEventListener("change", () => {
    const file = els.pdfRefInput.files && els.pdfRefInput.files[0];
    els.pdfRefInput.value = "";
    if (file) importPdfSize(file);
  });

  // Preview tabs & stage toolbar
  els.tabVector.addEventListener("click", () => {
    const item = activeItem();
    if (!item || !item.result) return;
    state.manualView = true;
    setView("vector");
  });

  els.tabOriginal.addEventListener("click", () => {
    if (!activeItem()) return;
    state.manualView = true;
    setView("original");
  });

  els.tabSplit.addEventListener("click", () => {
    const item = activeItem();
    if (!item || !item.result) return;
    state.manualView = true;
    setView("split");
  });

  els.zoomFitBtn.addEventListener("click", () => setZoom("fit"));
  els.zoom100Btn.addEventListener("click", () => setZoom(1));
  els.zoom200Btn.addEventListener("click", () => setZoom(2));
  els.zoomInBtn.addEventListener("click", () => stepZoom(1));
  els.zoomOutBtn.addEventListener("click", () => stepZoom(-1));

  els.checkerToggle.addEventListener("click", () => {
    state.checker = !state.checker;
    els.stage.classList.toggle("has-checker", state.checker);
    els.checkerToggle.classList.toggle("is-active", state.checker);
    els.checkerToggle.setAttribute("aria-pressed", String(state.checker));
  });

  // Reset & Export
  els.resetBtn.addEventListener("click", () => resetSettings(true));

  els.format.addEventListener("change", () => {
    updateDownloadLink();
    updateDownloadControls();
  });

  els.downloadBtn.addEventListener("click", (event) => {
    if (!activeItem()?.jobId || els.downloadBtn.classList.contains("is-disabled") || state.downloading) {
      event.preventDefault();
      return;
    }
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
      return;
    }
    event.preventDefault();
    downloadActive();
  });

  els.zipBtn.addEventListener("click", downloadZip);

  window.addEventListener("resize", syncSplitClip);

  // Clean up server jobs on page unload
  window.addEventListener("pagehide", (event) => {
    if (event.persisted) return;
    for (const item of state.items) {
      if (item.jobId) {
        fetch(`/api/jobs/${item.jobId}`, { method: "DELETE", keepalive: true }).catch(() => {});
      }
    }
  });

  /* ---------- Init ---------- */

  els.targetUnit.dataset.prev = els.targetUnit.value;
  state.globalLineWeight = Number(els.lineWeight.value) || 0;

  applyTheme(state.theme);
  setMode(state.mode, false);
  renderPageSizes();
  setTargetFieldsEnabled();
  setSplitPosition(50);
  bindSplitSlider();
  bindStageZoomPan();
  applyTranslations();
})();
