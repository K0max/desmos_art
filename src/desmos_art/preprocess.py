import argparse
from pathlib import Path
from typing import Optional

import cv2


# Image preprocessing (remove double-lines / small ellipses)
def get_skeleton(image_path: str = "./data/bocchi.jpeg", output_path: Optional[str] = None) -> str:
    """Use OpenCV to thin a bitmap into a single-pixel skeleton.

    Args:
        image_path: Path to the input image file.
        output_path: Optional output path; if omitted a file named
            "<stem>_skeleton.png" will be created alongside the input.

    Returns:
        The string path to the written skeleton image.
    """
    # Read image as grayscale and convert to binary
    img = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise FileNotFoundError(f"Input image not found: {image_path}")

    _, binary = cv2.threshold(img, 127, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)

    # Thinning algorithm (uses OpenCV ximgproc.thinning)
    skeleton = cv2.ximgproc.thinning(binary)

    # Determine output path
    in_path = Path(image_path)
    if output_path:
        out_path = Path(output_path)
    else:
        out_path = in_path.with_name(in_path.stem + "_skeleton.png")

    # Ensure parent directory exists
    if not out_path.parent.exists():
        out_path.parent.mkdir(parents=True, exist_ok=True)

    cv2.imwrite(str(out_path), skeleton)
    return str(out_path)


def _build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Generate skeleton image from input using OpenCV thinning")
    p.add_argument(
        "--input",
        "-i",
        required=False,
        default="./data/bocchi.jpeg",
        help="Input image path (default: ./data/bocchi.jpeg)",
    )
    p.add_argument("--output", "-o", required=False, help="Output image path (optional)")
    return p


if __name__ == "__main__":
    parser = _build_arg_parser()
    args = parser.parse_args()
    out = get_skeleton(args.input, args.output)
    print(f"Skeleton saved to: {out}")
