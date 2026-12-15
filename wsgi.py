#!/usr/bin/env python3
"""WSGI entrypoint for VektorStudio (Gunicorn, Waitress, or local development)."""

from __future__ import annotations

from vektorstudio import Config, create_app

config = Config.from_env()
app = create_app(config)


def main() -> None:
    if not config.potrace_available:
        print("WARNING: Potrace binary not found.")
        print("Install system potrace or run ./scripts/build-potrace.sh for B&W mode.")

    print(f"VektorStudio listening on http://{config.host}:{config.port}")

    if not config.debug:
        try:
            from waitress import serve
        except ImportError:
            serve = None
        if serve is not None:
            serve(app, host=config.host, port=config.port, threads=8)
            return

    app.run(host=config.host, port=config.port, debug=config.debug, threaded=True)


if __name__ == "__main__":
    main()
