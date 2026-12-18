"""CLI entrypoint for logo2cnipa."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .core import ConvertConfig, check_specimen_compliance, convert_logo


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="logo2cnipa",
        description="Convert logos into CNIPA-ready 300 DPI B&W trademark JPGs (<200KB), copyright samples, and clean SVGs.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_conv = sub.add_parser("convert", help="Convert a color/transparent logo into filing-ready assets.")
    p_conv.add_argument("input", help="Path to source logo image (PNG/JPG/WEBP).")
    p_conv.add_argument("-o", "--output-dir", required=True, help="Directory to write generated assets.")
    p_conv.add_argument("--size", type=int, default=1000, help="Square canvas size in pixels (default: 1000).")
    p_conv.add_argument("--dpi", type=int, default=300, help="Output DPI metadata (default: 300).")
    p_conv.add_argument("--padding", type=float, default=0.08, help="Safety margin ratio around logo (default: 0.08).")
    p_conv.add_argument("--max-kb", type=int, default=195, help="Maximum JPEG file size in KB (default: 195).")
    p_conv.add_argument("--threshold", type=int, default=None, help="Manual ink threshold 0..255 (default: auto Otsu).")

    p_chk = sub.add_parser("check", help="Verify whether a JPG meets standard CNIPA B&W technical rules.")
    p_chk.add_argument("file", help="Path to the JPEG specimen to inspect.")
    p_chk.add_argument("--max-kb", type=int, default=200, help="File size cap in KB (default: 200).")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "convert":
        src = Path(args.input).expanduser()
        if not src.exists():
            print(f"Error: input logo not found: {src}", file=sys.stderr)
            return 2

        cfg = ConvertConfig(
            size=args.size,
            dpi=args.dpi,
            padding_ratio=args.padding,
            max_kb=args.max_kb,
            ink_threshold=args.threshold,
        )
        out = convert_logo(src, Path(args.output_dir).expanduser(), cfg)
        rep = check_specimen_compliance(out.bw_grayscale_jpg)

        print(f"Generated CNIPA & vector package in: {out.bw_grayscale_jpg.parent}")
        print(f"  - B&W Grayscale JPG : {out.bw_grayscale_jpg.name} ({rep.size_kb:.1f} KB, {rep.width}x{rep.height}, {rep.dpi[0]} DPI)")
        print(f"  - Pure Ink B&W JPG  : {out.bw_ink_jpg.name} (Otsu threshold={out.otsu_used})")
        print(f"  - Copyright Color   : {out.copyright_color_jpg.name}")
        print(f"  - Vector SVG        : {out.vector_bw_svg.name}")
        print(f"  - QA Comparison     : {out.qa_comparison_png.name}")
        print(f"Compliance check      : {'PASS' if rep.passed else 'CHECK WARNINGS'}")
        return 0 if rep.passed else 1

    if args.command == "check":
        target = Path(args.file).expanduser()
        if not target.exists():
            print(f"Error: file not found: {target}", file=sys.stderr)
            return 2
        rep = check_specimen_compliance(target, max_kb=args.max_kb)
        print(f"File       : {rep.path.name}")
        print(f"Dimensions : {rep.width}x{rep.height} px")
        print(f"DPI        : {rep.dpi[0]}x{rep.dpi[1]}")
        print(f"Size       : {rep.size_kb:.1f} KB (limit {args.max_kb} KB)")
        print(f"Neutral B&W: {'YES' if rep.is_neutral_bw else 'NO'} (max RGB delta={rep.max_channel_diff})")
        if rep.passed:
            print("Result     : PASS")
            return 0
        print("Result     : FAIL")
        for msg in rep.messages:
            print(f"  ! {msg}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
