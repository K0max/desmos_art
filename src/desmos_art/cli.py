"""Command-line entrypoint for the desmos_art package.

This module parses CLI arguments and delegates processing to
the package implementation in ``svg_fit``.
"""

from __future__ import annotations

import argparse
import os
import svg_fit  # type: ignore


def main() -> None:
    parser = argparse.ArgumentParser(prog="desmos-art")
    parser.add_argument(
        "--input", "-i", required=True, help="Path to input SVG or raster image"
    )
    parser.add_argument("--output", "-o", required=True, help="Path to output JS file")
    parser.add_argument(
        "--samples",
        type=int,
        default=200,
        help="Samples per SVG path (when sampling non-bezier segments)",
    )
    parser.add_argument(
        "--tolerance",
        type=float,
        default=2.0,
        help="Join tolerance for nearby path endpoints (pixels)",
    )
    args = parser.parse_args()

    if not args.input.lower().endswith(".svg"):
        # Generate a temporary skeleton PNG using the preprocess module
        os.system(
            f"python -m desmos_art.preprocess -i {args.input} -o temp_skeleton.png"
        )
        # Use vtracer to convert raster skeleton to SVG (external tool)
        os.system(
            f"vtracer --input temp_skeleton.png --output temp.svg --mode spline --filter_speckle 10"  # noqa: F541
        )
        args.input = "temp.svg"

    svg_fit.process(
        input_path=args.input,
        output_path=args.output,
        samples=args.samples,
        tolerance=args.tolerance,
    )

    if not args.input.lower().endswith(".svg"):
        # Clean up temporary files
        try:
            os.remove("temp_skeleton.png")
        except OSError:
            pass
        try:
            os.remove("temp.svg")
        except OSError:
            pass


if __name__ == "__main__":
    main()
