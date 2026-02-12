"""Utilities to convert Bezier segments to Desmos-compatible LaTeX.

This module exposes `bezier_to_desmos_formula` which consumes a
``svgpathtools.Path`` and returns a list of expression dictionaries
ready to be emitted to the Desmos JS injector.
"""

from svgpathtools import CubicBezier, QuadraticBezier, Path, Line, Arc


def preprocess_path(paths):
    """Preprocess a list of paths by joining contiguous segments.

    This returns continuous subpaths suitable for further processing.
    """
    if not paths:
        return []

    # Join all segments into a single Path and split into continuous subpaths
    joined_paths = Path(*[seg for p in paths for seg in p])
    continuous = joined_paths.continuous_subpaths()
    return continuous


def format_float(v):
    """Format a float and strip unnecessary trailing decimals."""
    if abs(v - round(v)) < 1e-8:
        return str(int(round(v)))
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return s if s else "0"


def build_bezier_expr(a, b, c, d):
    """Build a Desmos-compatible polynomial expression string."""
    terms = []
    # t^3
    if abs(a) > 1e-8:
        coeff = format_float(a)
        if coeff == "1":
            terms.append("t^3")
        elif coeff == "-1":
            terms.append("-t^3")
        else:
            terms.append(f"{coeff}*t^3")
    # t^2
    if abs(b) > 1e-8:
        sign = "+" if b > 0 else ""
        coeff = format_float(b)
        if coeff == "1":
            terms.append(f"{sign}t^2")
        elif coeff == "-1":
            terms.append("-t^2")
        else:
            terms.append(f"{sign}{coeff}*t^2")
    # t
    if abs(c) > 1e-8:
        sign = "+" if c > 0 else ""
        coeff = format_float(c)
        if coeff == "1":
            terms.append(f"{sign}t")
        elif coeff == "-1":
            terms.append("-t")
        else:
            terms.append(f"{sign}{coeff}*t")
    # constant term
    if abs(d) > 1e-8 or not terms:
        sign = "+" if d > 0 and terms else ""
        coeff = format_float(d)
        terms.append(f"{sign}{coeff}")

    expr = "".join(terms)
    return expr if expr else "0"


def get_bezier_coeffs(p0, p1, p2, p3):
    """Compute cubic Bezier coefficients for a*t^3 + b*t^2 + c*t + d."""
    x0, y0 = p0.real, p0.imag
    x1, y1 = p1.real, p1.imag
    x2, y2 = p2.real, p2.imag
    x3, y3 = p3.real, p3.imag

    ax = -x0 + 3 * x1 - 3 * x2 + x3
    bx = 3 * x0 - 6 * x1 + 3 * x2
    cx = -3 * x0 + 3 * x1
    dx = x0

    ay = -y0 + 3 * y1 - 3 * y2 + y3
    by = 3 * y0 - 6 * y1 + 3 * y2
    cy = -3 * y0 + 3 * y1
    dy = y0

    return (ax, bx, cx, dx), (ay, by, cy, dy)


def bezier_to_desmos_formula(path, max_segments=60):
    """Convert a Path into a list of parametric expression dictionaries.

    The return value is a list of dicts with keys `latex`, `t_min`, and
    `t_max` suitable for later emission into the Desmos JS payload.
    """
    if not path:
        return []

    results = []
    num_segments = len(path)

    for start_idx in range(0, num_segments, max_segments):
        end_idx = min(start_idx + max_segments, num_segments)
        x_exprs, y_exprs = [], []

        for i in range(start_idx, end_idx):
            seg = path[i]

            # 1. Extract or convert control points
            if isinstance(seg, CubicBezier):
                p0, p1, p2, p3 = seg.start, seg.control1, seg.control2, seg.end
            elif isinstance(seg, QuadraticBezier):
                # Convert quadratic to cubic equivalent
                p0 = seg.start
                p1 = (2 * seg.start + seg.control) / 3
                p2 = (seg.start + 2 * seg.control) / 3
                p3 = seg.end
            elif isinstance(seg, Line):
                # Treat a straight line as a degenerate cubic Bezier
                p0, p1, p2, p3 = seg.start, seg.start, seg.end, seg.end
            elif isinstance(seg, Arc):
                # Sample the arc at 2 interior points and fit a simple cubic
                # Bezier approximation. For higher accuracy, split the Arc
                # into multiple Bezier segments.
                p0 = seg.start
                p3 = seg.end
                p1 = seg.point(0.33)
                p2 = seg.point(0.66)
            else:
                continue

            # 2. Compute coefficients
            (ax, bx, cx, dx), (ay, by, cy, dy) = get_bezier_coeffs(p0, p1, p2, p3)

            # 3. Build polynomial expression for each coordinate
            def build_poly(a, b, c, d):
                parts = []
                if abs(a) > 1e-7:
                    parts.append(f"{format_float(a)}t^3")
                if abs(b) > 1e-7:
                    parts.append(f"{format_float(b)}t^2")
                if abs(c) > 1e-7:
                    parts.append(f"{format_float(c)}t")
                if abs(d) > 1e-7 or not parts:
                    parts.append(format_float(d))
                return "+".join(parts).replace("+-", "-")

            x_exprs.append(build_poly(ax, bx, cx, dx))
            # Apply Y-axis flip here to convert SVG Y-down to Desmos Y-up
            y_exprs.append(f"-({build_poly(ay, by, cy, dy)})")

        x_list = "[" + ",".join(x_exprs) + "]"
        y_list = "[" + ",".join(y_exprs) + "]"

        results.append({"latex": f"({x_list}, {y_list})", "t_min": 0, "t_max": 1})
    return results
