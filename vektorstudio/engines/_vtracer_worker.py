"""Isolated subprocess worker for VTracer color vectorization.

Invoked as:
    python -m vektorstudio.engines._vtracer_worker [--cpu-limit N] [--fsize-limit N] -- <input_png> <output_svg> <params_json>
"""

from __future__ import annotations

import json
import sys


def _apply_rlimits(cpu_limit: int | None, fsize_limit: int | None) -> None:
    try:
        import resource
    except ImportError:
        return

    if cpu_limit is not None and cpu_limit > 0:
        try:
            resource.setrlimit(resource.RLIMIT_CPU, (cpu_limit, cpu_limit))
        except (OSError, ValueError):
            pass

    if fsize_limit is not None and fsize_limit > 0:
        try:
            resource.setrlimit(resource.RLIMIT_FSIZE, (fsize_limit, fsize_limit))
        except (OSError, ValueError):
            pass


def main(argv: list[str]) -> int:
    args = argv[1:]
    cpu_limit: int | None = None
    fsize_limit: int | None = None

    idx = 0
    while idx < len(args):
        token = args[idx]
        if token == "--":
            idx += 1
            break
        if token == "--cpu-limit" and idx + 1 < len(args):
            try:
                cpu_limit = int(args[idx + 1])
            except ValueError:
                print("Invalid --cpu-limit value", file=sys.stderr)
                return 2
            idx += 2
        elif token == "--fsize-limit" and idx + 1 < len(args):
            try:
                fsize_limit = int(args[idx + 1])
            except ValueError:
                print("Invalid --fsize-limit value", file=sys.stderr)
                return 2
            idx += 2
        else:
            break

    positional = args[idx:]
    if len(positional) != 3:
        print(
            "Usage: _vtracer_worker [--cpu-limit N] [--fsize-limit N] -- <input_path> <output_path> <params_json>",
            file=sys.stderr,
        )
        return 2

    _apply_rlimits(cpu_limit, fsize_limit)

    input_path, output_path, params_raw = positional
    try:
        params = json.loads(params_raw)
    except json.JSONDecodeError as exc:
        print(f"Invalid parameters JSON: {exc}", file=sys.stderr)
        return 2

    try:
        import vtracer
    except ImportError as exc:
        print(f"vtracer not installed: {exc}", file=sys.stderr)
        return 3

    try:
        vtracer.convert_image_to_svg_py(
            input_path,
            output_path,
            colormode=str(params["colormode"]),
            hierarchical=str(params["hierarchical"]),
            mode=str(params["mode"]),
            filter_speckle=int(params["filter_speckle"]),
            color_precision=int(params["color_precision"]),
            layer_difference=int(params["layer_difference"]),
            corner_threshold=int(params["corner_threshold"]),
            length_threshold=float(params["length_threshold"]),
            splice_threshold=int(params["splice_threshold"]),
            path_precision=int(params["path_precision"]),
        )
    except Exception as exc:
        print(f"vtracer error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
