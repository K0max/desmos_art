"""SVG -> Desmos expression pipeline.

This module reads an SVG file, optionally transforms and simplifies the
paths, converts path segments (cubic/quadratic) to Desmos-compatible
parametric expressions and writes a JS file that injects those
expressions into Desmos.

The heavy lifting of converting individual Bezier segments to Desmos
latex is delegated to `bezier.bezier_to_desmos_formula`.

Functions are written to be importable and testable; the CLI only
delegates to `process()`.
"""

from __future__ import annotations

from typing import Iterable
import json

import svgpathtools
from svgpathtools import Path, Line, CubicBezier, QuadraticBezier

from bezier import bezier_to_desmos_formula  # type: ignore


def _sample_bbox(
    paths: Iterable[Path], samples_per_seg: int = 8
) -> tuple[float, float, float, float]:
    """Compute bounding box (minx, miny, maxx, maxy) by sampling segments.

    Sampling is robust if Path doesn't provide an explicit bbox method.
    """
    minx = miny = float("inf")
    maxx = maxy = float("-inf")
    for path in paths:
        for seg in path:
            for i in range(samples_per_seg + 1):
                t = i / samples_per_seg
                p = seg.point(t)
                x, y = float(p.real), float(p.imag)
                minx = min(minx, x)
                miny = min(miny, y)
                maxx = max(maxx, x)
                maxy = max(maxy, y)
    if minx == float("inf"):
        return 0.0, 0.0, 0.0, 0.0
    return minx, miny, maxx, maxy


def _transform_point(z: complex, cx: float, cy: float, scale: float) -> complex:
    """Translate so that center is at origin, scale, and flip Y for Desmos.

    SVG coordinates typically increase downward for Y; Desmos uses
    math coordinates with Y up. We flip Y by negating the Y component.
    """
    x = (z.real - cx) * scale
    y = (z.imag - cy) * scale
    return complex(x, -y)


def _transform_segment(seg, cx: float, cy: float, scale: float, samples: int = 8):
    """Return a transformed segment of the same logical type.

    - CubicBezier and QuadraticBezier are preserved and rebuilt with
        transformed control points.
    - Line segments are rebuilt.
    - Other segment types are sampled and represented as short Lines.
    """
    if isinstance(seg, CubicBezier):
        p0 = _transform_point(seg.start, cx, cy, scale)
        p1 = _transform_point(seg.control1, cx, cy, scale)
        p2 = _transform_point(seg.control2, cx, cy, scale)
        p3 = _transform_point(seg.end, cx, cy, scale)
        return CubicBezier(p0, p1, p2, p3)

    if isinstance(seg, QuadraticBezier):
        p0 = _transform_point(seg.start, cx, cy, scale)
        p1 = _transform_point(seg.control, cx, cy, scale)
        p2 = _transform_point(seg.end, cx, cy, scale)
        return QuadraticBezier(p0, p1, p2)

    if isinstance(seg, Line):
        p0 = _transform_point(seg.start, cx, cy, scale)
        p1 = _transform_point(seg.end, cx, cy, scale)
        return Line(p0, p1)

    # Fallback: sample the segment and approximate with short lines
    pts = [
        _transform_point(seg.point(t / samples), cx, cy, scale)
        for t in range(samples + 1)
    ]
    lines = [Line(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    return lines


def _transform_path(
    path: Path, cx: float, cy: float, scale: float, samples: int = 8
) -> Path:
    """Return a new Path whose segments are transformed (scaled+translated+flipped).

    If segments are split into multiple short Lines (fallback), they are
    flattened into the returned Path.
    """
    new_segs = []
    for seg in path:
        tseg = _transform_segment(seg, cx, cy, scale, samples=samples)
        if isinstance(tseg, list):
            new_segs.extend(tseg)
        else:
            new_segs.append(tseg)
    return Path(*new_segs)


def _paths_to_desmos_expressions(paths):
    """Convert transformed paths into Desmos-compatible expression dicts."""
    expressions = []
    for path in paths:
        # Call bezier conversion which returns a list of dicts
        formula_data_list = bezier_to_desmos_formula(path)

        for data in formula_data_list:
            expressions.append(
                {
                    "type": "expression",
                    "latex": data["latex"],
                    "color": "#000000",
                    "parametricDomain": {
                        "min": str(data["t_min"]),
                        "max": str(data["t_max"]),
                    },
                    "lineWidth": 2,
                }
            )
    return expressions


def write_desmos_js(expressions: list[dict], out_path: str) -> None:
    """Write a JS file that injects the expressions into a Desmos calculator.

    The produced file follows a small template that locates a Desmos
    calculator element and sets the provided expressions.
    """
    # JSON stringify but keep keys in double quotes; LaTeX may contain backslashes
    expr_json = json.dumps(expressions, ensure_ascii=False, indent=2)
    js = (
        "(function() {\n"
        "    const expressions = " + expr_json + ";\n"
        "    // Auto-locate a Desmos calculator element on the page\n"
        "    const calcEl = document.querySelector('.dcg-grapher-city') || document.body;\n"
        "    const calc = Desmos.GraphingCalculator(calcEl);\n\n"
        "    calc.setExpressions(expressions);\n"
        "    console.log('Successfully injected ' + expressions.length + ' expressions.');\n"
        "})();\n"
    )
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(js)


def join_nearby_paths(paths, tolerance=2.0):
    """Merge paths whose endpoints are within `tolerance` pixels.

    This reduces the number of separate path objects by joining near neighbors
    and filling small gaps with straight Line segments when necessary.
    """
    if not paths:
        return []

    # Convert paths into a mutable list for in-place joining
    combined_paths = list(paths)
    changed = True

    while changed:
        changed = False
        i = 0
        while i < len(combined_paths):
            p1 = combined_paths[i]
            if len(p1) == 0:
                combined_paths.pop(i)
                continue

            p1_start, p1_end = p1.start, p1.end

            found_neighbor = False
            for j in range(i + 1, len(combined_paths)):
                p2 = combined_paths[j]
                if len(p2) == 0:
                    continue

                p2_start, p2_end = p2.start, p2.end

                # Consider 4 possible endpoint connections (tail->head, tail->tail, head->head, head->tail)
                connections = [
                    (abs(p1_end - p2_start), False, False),
                    (abs(p1_end - p2_end), False, True),
                    (abs(p1_start - p2_start), True, False),
                    (abs(p1_start - p2_end), True, True),
                ]

                # Choose the closest connection
                dist, rev_p1, rev_p2 = min(connections, key=lambda x: x[0])

                if dist < tolerance:
                    # Perform the join operation
                    new_p1 = p1.reversed() if rev_p1 else p1
                    new_p2 = p2.reversed() if rev_p2 else p2

                    # Fill small gaps with a straight line if endpoints do not exactly match
                    if dist > 0:
                        gap_filler = Line(new_p1.end, new_p2.start)
                        combined_paths[i] = Path(*new_p1, gap_filler, *new_p2)
                    else:
                        combined_paths[i] = Path(*new_p1, *new_p2)

                    combined_paths.pop(j)
                    changed = True
                    found_neighbor = True
                    break

            if not found_neighbor:
                # If a path is nearly closed but not flagged as closed, close it by adding a tiny line
                if abs(p1.start - p1.end) < tolerance and not p1.isclosed():
                    gap_filler = Line(p1.end, p1.start)
                    combined_paths[i] = Path(*p1, gap_filler)
                i += 1

    return combined_paths


def process(
    input_path: str,
    output_path: str,
    samples: int = 200,
    tolerance: float = 2.0,
) -> None:
    """High-level entrypoint: read SVG and produce Desmos JS file.

    - `input_path`: path to an SVG file.
    - `output_path`: js file to write.
    - `samples`: sampling used when approximating non-Bezier segments.
    - `tolerance`: tolerance in pixels for joining nearby path endpoints.
    """
    # Read all paths from the SVG
    paths, attributes, svg_attributes = svgpathtools.svg2paths2(input_path)
    # Join nearby path endpoints (within `tolerance`) to reduce expression count
    paths = join_nearby_paths(paths, tolerance=tolerance)

    if not paths:
        raise RuntimeError(f"No paths found in SVG: {input_path}")

    # compute bbox
    minx, miny, maxx, maxy = _sample_bbox(paths, samples_per_seg=12)
    width = maxx - minx
    height = maxy - miny
    if width <= 0 or height <= 0:
        scale = 1.0
    else:
        target_size = 10.0
        scale = target_size / max(width, height)

    cx = (minx + maxx) / 2.0
    cy = (miny + maxy) / 2.0

    transformed = []
    for p in paths:
        tp = _transform_path(p, cx, cy, scale)
        transformed.append(tp)

    expressions = _paths_to_desmos_expressions(transformed)

    write_desmos_js(expressions, output_path)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(prog="svg_fit")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--samples", type=int, default=200)
    parser.add_argument("--tolerance", type=float, default=2.0)
    args = parser.parse_args()
    process(
        args.input,
        args.output,
        samples=args.samples,
        tolerance=args.tolerance,
    )
