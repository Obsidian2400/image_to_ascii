#!/usr/bin/env python3
"""Convert almost any image supported by Pillow into terminal ASCII art.

Examples:
    python image_to_ascii.py photo.jpg
    python image_to_ascii.py photo.jpg --width 140
    python image_to_ascii.py photo.jpg --width 120 --no-color
    python image_to_ascii.py photo.jpg --dither

Requires Pillow and NumPy. The output is static (no animation).
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

# Ordered from visually darkest to brightest. You can replace this with
# --ramp to use a different set of characters.
DEFAULT_RAMP = " .'`^\",:;Il!i~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"


def parse_hex_color(value: str) -> tuple[int, int, int]:
    """Parse an RGB color written as RRGGBB or #RRGGBB."""
    value = value.strip().removeprefix("#")
    if len(value) != 6:
        raise argparse.ArgumentTypeError("background must be a hex color such as #000000")
    try:
        return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]
    except ValueError as exc:
        raise argparse.ArgumentTypeError("background must be a hex color such as #000000") from exc


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert an image into detailed, static ASCII art in your terminal."
    )
    parser.add_argument("image", type=Path, help="input image (PNG, JPG, WEBP, GIF, TIFF, etc.)")
    parser.add_argument(
        "--width", "-W", type=int, default=None,
        help="maximum output width in characters (default: fit terminal width)",
    )
    parser.add_argument(
        "--height", "-H", type=int, default=None,
        help="maximum output height in rows (default: fit terminal height)",
    )
    parser.add_argument(
        "--char-aspect", type=float, default=0.50,
        help="character cell width/height ratio; usually 0.45-0.60 (default: 0.50)",
    )
    parser.add_argument(
        "--ramp", default=DEFAULT_RAMP,
        help="characters ordered from darkest to brightest",
    )
    parser.add_argument(
        "--contrast", type=float, default=1.0,
        help="ASCII contrast (1.0 = unchanged; higher = more contrast)",
    )
    parser.add_argument(
        "--brightness", type=float, default=1.0,
        help="ASCII brightness (1.0 = unchanged)",
    )
    parser.add_argument(
        "--dither", action="store_true",
        help="use Floyd-Steinberg dithering to reduce tonal banding",
    )
    color_group = parser.add_mutually_exclusive_group()
    color_group.add_argument("--color", dest="color", action="store_true", help="force 24-bit terminal colors")
    color_group.add_argument("--no-color", dest="color", action="store_false", help="output plain monochrome ASCII")
    parser.set_defaults(color=None)
    parser.add_argument(
        "--background", type=parse_hex_color, default=(0, 0, 0), metavar="RRGGBB",
        help="background used for transparent image areas (default: 000000)",
    )
    return parser.parse_args()


def load_image(path: Path, background: tuple[int, int, int]) -> Image.Image:
    """Open an image, apply its EXIF orientation, and composite transparency."""
    with Image.open(path) as opened:
        # Pillow loads the first frame of animated formats such as GIF/WebP.
        image = ImageOps.exif_transpose(opened)
        rgba = image.convert("RGBA")

    base = Image.new("RGBA", rgba.size, (*background, 255))
    base.alpha_composite(rgba)
    return base.convert("RGB")


def fit_dimensions(
    image_width: int,
    image_height: int,
    max_columns: int,
    max_rows: int,
    char_aspect: float,
) -> tuple[int, int]:
    """Fit the image into a character-cell box without distorting its aspect ratio."""
    # Displayed width / displayed height equals
    # (columns * char_aspect) / rows.
    image_aspect = image_width / image_height
    columns = max_columns
    rows = max(1, round(columns / image_aspect * char_aspect))

    if rows > max_rows:
        rows = max_rows
        columns = max(1, round(rows * image_aspect / char_aspect))

    return columns, rows


def floyd_steinberg(values: np.ndarray, levels: int) -> np.ndarray:
    """Quantize brightness with Floyd-Steinberg error diffusion."""
    work = np.clip(values, 0.0, 1.0).astype(np.float32).copy()
    height, width = work.shape
    result = np.empty((height, width), dtype=np.int32)
    scale = levels - 1

    for y in range(height):
        for x in range(width):
            old = float(np.clip(work[y, x], 0.0, 1.0))
            new_index = int(round(old * scale))
            result[y, x] = new_index
            error = old - (new_index / scale)

            if x + 1 < width:
                work[y, x + 1] += error * (7.0 / 16.0)
            if y + 1 < height:
                if x > 0:
                    work[y + 1, x - 1] += error * (3.0 / 16.0)
                work[y + 1, x] += error * (5.0 / 16.0)
                if x + 1 < width:
                    work[y + 1, x + 1] += error * (1.0 / 16.0)

    return result


def image_to_ascii(
    image: Image.Image,
    columns: int,
    rows: int,
    ramp: str,
    contrast: float,
    brightness_adjustment: float,
    dither: bool,
    use_color: bool,
) -> str:
    """Downsample the image to character cells and build the ASCII output."""
    # BOX computes area averages when shrinking, avoiding aliasing and preserving
    # the overall brightness of details smaller than one terminal character.
    small = image.resize((columns, rows), Image.Resampling.BOX)
    rgb = np.asarray(small, dtype=np.uint8)

    # Perceived luminance (sRGB luma) is more suitable for character density
    # than a simple arithmetic RGB average.
    luminance = (
        0.2126 * rgb[..., 0].astype(np.float32)
        + 0.7152 * rgb[..., 1].astype(np.float32)
        + 0.0722 * rgb[..., 2].astype(np.float32)
    ) / 255.0

    # Apply gentle, user-configurable tonal adjustments only to character choice.
    luminance = (luminance - 0.5) * contrast + 0.5
    luminance *= brightness_adjustment
    luminance = np.clip(luminance, 0.0, 1.0)

    if dither:
        indices = floyd_steinberg(luminance, len(ramp))
    else:
        indices = np.rint(luminance * (len(ramp) - 1)).astype(np.int32)

    lines: list[str] = []
    for y in range(rows):
        pieces: list[str] = []
        previous_rgb: tuple[int, int, int] | None = None

        for x in range(columns):
            char = ramp[indices[y, x]]

            if use_color and char != " ":
                red, green, blue = (int(channel) for channel in rgb[y, x])
                current_rgb = (red, green, blue)
                if current_rgb != previous_rgb:
                    pieces.append(f"\033[38;2;{red};{green};{blue}m")
                    previous_rgb = current_rgb
                pieces.append(char)
            else:
                pieces.append(char)

        if use_color:
            pieces.append("\033[0m")
        lines.append("".join(pieces))

    return "\n".join(lines)


def main() -> int:
    args = parse_args()

    if not args.image.is_file():
        print(f"Error: image not found: {args.image}", file=sys.stderr)
        return 1
    if args.width is not None and args.width < 1:
        print("Error: --width must be at least 1.", file=sys.stderr)
        return 2
    if args.height is not None and args.height < 1:
        print("Error: --height must be at least 1.", file=sys.stderr)
        return 2
    if args.char_aspect <= 0:
        print("Error: --char-aspect must be greater than zero.", file=sys.stderr)
        return 2
    if len(args.ramp) < 2 or "\n" in args.ramp or "\r" in args.ramp:
        print("Error: --ramp must contain at least two characters on one line.", file=sys.stderr)
        return 2
    if args.contrast < 0 or args.brightness < 0:
        print("Error: --contrast and --brightness cannot be negative.", file=sys.stderr)
        return 2

    try:
        image = load_image(args.image.expanduser(), args.background)
    except (OSError, ValueError) as exc:
        print(f"Could not open image '{args.image}': {exc}", file=sys.stderr)
        return 1

    terminal = shutil.get_terminal_size(fallback=(100, 30))
    max_columns = args.width if args.width is not None else max(1, terminal.columns - 1)
    max_rows = args.height if args.height is not None else max(1, terminal.lines - 1)
    columns, rows = fit_dimensions(
        image.width, image.height, max_columns, max_rows, args.char_aspect
    )

    # Auto-enable color in an interactive terminal; respect NO_COLOR.
    if args.color is None:
        use_color = sys.stdout.isatty() and "NO_COLOR" not in os.environ
    else:
        use_color = args.color

    try:
        result = image_to_ascii(
            image=image,
            columns=columns,
            rows=rows,
            ramp=args.ramp,
            contrast=args.contrast,
            brightness_adjustment=args.brightness,
            dither=args.dither,
            use_color=use_color,
        )
        print(result)
    except BrokenPipeError:
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
