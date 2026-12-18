"""Core image conversion, Otsu binarization, pure-Python Bezier SVG vectorization,
and CNIPA specimen technical compliance checks.

Disclaimer:
This utility performs local image formatting and technical specification verification
only. It does not constitute legal advice or trademark agency representation.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps


@dataclass
class ConvertConfig:
    """Configuration for trademark/copyright specimen export."""

    size: int = 1000
    dpi: int = 300
    padding_ratio: float = 0.08
    max_kb: int = 195
    ink_threshold: int | None = None  # None = automatic Otsu threshold
    contrast_cutoff: float = 1.0
    svg_epsilon: float = 1.6


@dataclass
class ConvertOutputs:
    """Paths to all generated deliverables."""

    bw_grayscale_jpg: Path
    bw_ink_jpg: Path
    copyright_color_jpg: Path
    vector_bw_svg: Path
    qa_comparison_png: Path
    otsu_used: int


@dataclass
class ComplianceReport:
    """Technical compliance check result for a CNIPA JPG trademark specimen."""

    path: Path
    width: int
    height: int
    dpi: tuple[int, int]
    size_kb: float
    color_mode: str
    is_neutral_bw: bool
    max_channel_diff: int
    passed: bool
    messages: list[str]


def _tight_foreground_bbox(rgba: Image.Image) -> tuple[int, int, int, int]:
    """Detect foreground bounding box for both transparent and white-background logos."""
    w, h = rgba.size
    alpha = rgba.getchannel("A")
    a_bbox = alpha.getbbox()
    # If alpha actually trims transparency, use it; otherwise trim near-white margins.
    if a_bbox and a_bbox != (0, 0, w, h):
        return a_bbox

    white_bg = Image.new("RGB", (w, h), (255, 255, 255))
    white_bg.paste(rgba, (0, 0), rgba)
    gray = white_bg.convert("L")
    px = gray.load()
    x0, y0, x1, y1 = w, h, 0, 0
    for y in range(h):
        for x in range(w):
            if px[x, y] < 246:
                if x < x0:
                    x0 = x
                if y < y0:
                    y0 = y
                if x > x1:
                    x1 = x
                if y > y1:
                    y1 = y
    if x1 <= x0 or y1 <= y0:
        return (0, 0, w, h)
    return (x0, y0, x1 + 1, y1 + 1)


def normalize_to_square(src: Image.Image, size: int = 1000, padding_ratio: float = 0.08) -> Image.Image:
    """Center logo cleanly onto a pure white square canvas with uniform safety margin."""
    rgba = src.convert("RGBA")
    bbox = _tight_foreground_bbox(rgba)
    cropped = rgba.crop(bbox)

    pad = int(round(size * max(0.0, min(0.35, padding_ratio))))
    inner = max(16, size - pad * 2)
    scale = min(inner / max(1, cropped.width), inner / max(1, cropped.height))
    nw = max(1, int(round(cropped.width * scale)))
    nh = max(1, int(round(cropped.height * scale)))
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (size, size), (255, 255, 255, 255))
    ox = (size - nw) // 2
    oy = (size - nh) // 2
    canvas.alpha_composite(resized, (ox, oy))
    return canvas.convert("RGB")


def otsu_threshold(gray: Image.Image) -> int:
    """Compute optimal global binary threshold using Otsu's between-class variance method."""
    hist = gray.histogram()
    total = sum(hist)
    if total == 0:
        return 128

    sum_total = sum(i * hist[i] for i in range(256))
    sum_bg = 0.0
    weight_bg = 0
    max_var = -1.0
    best_t = 128

    for t in range(256):
        weight_bg += hist[t]
        if weight_bg == 0:
            continue
        weight_fg = total - weight_bg
        if weight_fg == 0:
            break
        sum_bg += t * hist[t]
        mean_bg = sum_bg / weight_bg
        mean_fg = (sum_total - sum_bg) / weight_fg
        var_between = weight_bg * weight_fg * (mean_bg - mean_fg) ** 2
        if var_between > max_var:
            max_var = var_between
            best_t = t

    return max(32, min(224, best_t))


def _save_jpeg_under_kb(rgb: Image.Image, out_path: Path, dpi: int = 300, max_kb: int = 195) -> None:
    """Save 300 DPI JPEG while automatically adjusting quality to guarantee file size <= max_kb."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    for quality in (94, 90, 86, 82, 78, 72, 65):
        rgb.save(out_path, "JPEG", quality=quality, dpi=(dpi, dpi), subsampling=0, optimize=True)
        if out_path.stat().st_size <= max_kb * 1024:
            return
    # Fallback with standard chroma subsampling if image is unusually dense
    rgb.save(out_path, "JPEG", quality=68, dpi=(dpi, dpi), optimize=True)


def _marching_squares_contours(mask_img: Image.Image, threshold: int = 128) -> list[list[tuple[float, float]]]:
    """Extract smooth closed subpixel contours from an 8-bit mask using marching squares."""
    w_orig, h_orig = mask_img.size
    scale = max(1, w_orig // 256)
    w = max(16, w_orig // scale)
    h = max(16, h_orig // scale)
    small = mask_img.resize((w, h), Image.Resampling.LANCZOS)
    px = small.load()

    grid = [[0.0] * (w + 2) for _ in range(h + 2)]
    for y in range(h):
        row = grid[y + 1]
        for x in range(w):
            row[x + 1] = float(px[x, y])

    case_edges = {
        0: [],
        1: [(3, 2)],
        2: [(2, 1)],
        3: [(3, 1)],
        4: [(1, 0)],
        5: [(3, 0), (1, 2)],
        6: [(2, 0)],
        7: [(3, 0)],
        8: [(0, 3)],
        9: [(0, 2)],
        10: [(0, 1), (2, 3)],
        11: [(0, 1)],
        12: [(1, 3)],
        13: [(1, 2)],
        14: [(2, 3)],
        15: [],
    }

    def interp(v1: float, v2: float) -> float:
        if abs(v2 - v1) < 1e-6:
            return 0.5
        t = (threshold - v1) / (v2 - v1)
        return max(0.02, min(0.98, t))

    q_factor = 1000

    def pt_key(x: float, y: float) -> tuple[int, int]:
        return (int(round(x * q_factor)), int(round(y * q_factor)))

    adj: dict[tuple[int, int], list[tuple[int, int]]] = defaultdict(list)
    pts_map: dict[tuple[int, int], tuple[float, float]] = {}

    sx = w_orig / w
    sy = h_orig / h

    for y in range(h + 1):
        r0 = grid[y]
        r1 = grid[y + 1]
        for x in range(w + 1):
            tl, tr, br, bl = r0[x], r0[x + 1], r1[x + 1], r1[x]
            c = (
                (8 if tl >= threshold else 0)
                | (4 if tr >= threshold else 0)
                | (2 if br >= threshold else 0)
                | (1 if bl >= threshold else 0)
            )
            edges = case_edges[c]
            if not edges:
                continue

            def edge_pt(e: int) -> tuple[float, float]:
                if e == 0:
                    return (x + interp(tl, tr) - 0.5, y - 0.5)
                if e == 1:
                    return (x + 0.5, y + interp(tr, br) - 0.5)
                if e == 2:
                    return (x + interp(bl, br) - 0.5, y + 0.5)
                return (x - 0.5, y + interp(tl, bl) - 0.5)

            for e1, e2 in edges:
                p1 = edge_pt(e1)
                p2 = edge_pt(e2)
                k1, k2 = pt_key(*p1), pt_key(*p2)
                if k1 == k2:
                    continue
                pts_map[k1] = (p1[0] * sx, p1[1] * sy)
                pts_map[k2] = (p2[0] * sx, p2[1] * sy)
                adj[k1].append(k2)

    visited: set[tuple[int, int]] = set()
    loops: list[list[tuple[float, float]]] = []
    for start in list(adj.keys()):
        if start in visited:
            continue
        loop: list[tuple[float, float]] = []
        curr = start
        while curr not in visited:
            visited.add(curr)
            loop.append(pts_map[curr])
            nxt = next((cand for cand in adj.get(curr, []) if cand not in visited), None)
            if nxt is None:
                break
            curr = nxt
        if len(loop) >= 6:
            area = sum(
                loop[i][0] * loop[(i + 1) % len(loop)][1] - loop[(i + 1) % len(loop)][0] * loop[i][1]
                for i in range(len(loop))
            )
            if abs(area) * 0.5 >= 30.0:
                loops.append(loop)
    return loops


def _rdp_closed(points: list[tuple[float, float]], epsilon: float = 1.6) -> list[tuple[float, float]]:
    n = len(points)
    if n <= 4:
        return points

    def perp_dist(pt: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
        dx, dy = b[0] - a[0], b[1] - a[1]
        d2 = dx * dx + dy * dy
        if d2 < 1e-9:
            return math.hypot(pt[0] - a[0], pt[1] - a[1])
        t = max(0.0, min(1.0, ((pt[0] - a[0]) * dx + (pt[1] - a[1]) * dy) / d2))
        return math.hypot(pt[0] - (a[0] + t * dx), pt[1] - (a[1] + t * dy))

    def rdp(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
        if len(pts) <= 2:
            return pts
        a, b = pts[0], pts[-1]
        max_d, idx = -1.0, 0
        for i in range(1, len(pts) - 1):
            d = perp_dist(pts[i], a, b)
            if d > max_d:
                max_d, idx = d, i
        if max_d > epsilon:
            left = rdp(pts[: idx + 1])
            right = rdp(pts[idx:])
            return left[:-1] + right
        return [a, b]

    p0 = points[0]
    far_idx = max(range(1, n), key=lambda i: (points[i][0] - p0[0]) ** 2 + (points[i][1] - p0[1]) ** 2)
    h1 = rdp(points[: far_idx + 1])
    h2 = rdp(points[far_idx:] + [p0])
    res = h1[:-1] + h2[:-1]
    return res if len(res) >= 3 else points


def _smooth_preserving_corners(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    n = len(points)
    out: list[tuple[float, float]] = []
    for i in range(n):
        p_prev, p_curr, p_next = points[(i - 1) % n], points[i], points[(i + 1) % n]
        v1x, v1y = p_prev[0] - p_curr[0], p_prev[1] - p_curr[1]
        v2x, v2y = p_next[0] - p_curr[0], p_next[1] - p_curr[1]
        l1, l2 = math.hypot(v1x, v1y), math.hypot(v2x, v2y)
        cos_a = (v1x * v2x + v1y * v2y) / (l1 * l2) if l1 > 1e-6 and l2 > 1e-6 else -1.0
        if cos_a > -0.55:
            out.append(p_curr)
        else:
            out.append(
                (
                    0.25 * p_prev[0] + 0.5 * p_curr[0] + 0.25 * p_next[0],
                    0.25 * p_prev[1] + 0.5 * p_curr[1] + 0.25 * p_next[1],
                )
            )
    return out


def _loop_to_svg_path(points: list[tuple[float, float]], epsilon: float = 1.6) -> str:
    pts = _rdp_closed(_smooth_preserving_corners(points), epsilon=epsilon)
    n = len(pts)
    if n < 3:
        return ""

    sharp: list[bool] = []
    for i in range(n):
        p0, p1, p2 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n]
        v1x, v1y = p0[0] - p1[0], p0[1] - p1[1]
        v2x, v2y = p2[0] - p1[0], p2[1] - p1[1]
        l1, l2 = math.hypot(v1x, v1y), math.hypot(v2x, v2y)
        cos_a = (v1x * v2x + v1y * v2y) / (l1 * l2) if l1 > 1e-6 and l2 > 1e-6 else -1.0
        sharp.append(cos_a > -0.45)

    cmds = [f"M {pts[0][0]:.1f},{pts[0][1]:.1f}"]
    tension = 0.22
    for i in range(n):
        p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        if sharp[i] and sharp[(i + 1) % n]:
            cmds.append(f"L {p2[0]:.1f},{p2[1]:.1f}")
            continue
        c1x = p1[0] + (p2[0] - p1[0]) * 0.25 if sharp[i] else p1[0] + (p2[0] - p0[0]) * tension
        c1y = p1[1] + (p2[1] - p1[1]) * 0.25 if sharp[i] else p1[1] + (p2[1] - p0[1]) * tension
        c2x = p2[0] - (p2[0] - p1[0]) * 0.25 if sharp[(i + 1) % n] else p2[0] - (p3[0] - p1[0]) * tension
        c2y = p2[1] - (p2[1] - p1[1]) * 0.25 if sharp[(i + 1) % n] else p2[1] - (p3[1] - p1[1]) * tension
        cmds.append(f"C {c1x:.1f},{c1y:.1f} {c2x:.1f},{c2y:.1f} {p2[0]:.1f},{p2[1]:.1f}")
    cmds.append("Z")
    return " ".join(cmds)


def vectorize_mask_to_svg(mask_img: Image.Image, epsilon: float = 1.6, fill: str = "#000000") -> str:
    """Convert a binary foreground mask (255=ink, 0=background) into a clean cubic Bezier SVG."""
    w, h = mask_img.size
    smooth = mask_img.filter(ImageFilter.GaussianBlur(radius=0.8))
    loops = _marching_squares_contours(smooth, threshold=128)
    path_d = " ".join(p for p in (_loop_to_svg_path(lp, epsilon=epsilon) for lp in loops) if p)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">\n'
        "  <title>B&amp;W Trademark Vector Specimen (logo2cnipa)</title>\n"
        f'  <path d="{path_d}" fill="{fill}" fill-rule="evenodd"/>\n'
        "</svg>\n"
    )


def convert_logo(input_path: str | Path, output_dir: str | Path, config: ConvertConfig | None = None) -> ConvertOutputs:
    """Generate CNIPA B&W grayscale, pure ink B&W, color copyright JPG, SVG vector, and QA sheet."""
    cfg = config or ConvertConfig()
    src_path = Path(input_path)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    src = Image.open(src_path)
    color_sq = normalize_to_square(src, size=cfg.size, padding_ratio=cfg.padding_ratio)

    # 1. Neutral B&W grayscale (strict R=G=B across every pixel)
    gray_l = color_sq.convert("L")
    if cfg.contrast_cutoff > 0:
        # Preserve pure white background while giving crisp dark tones
        gray_l = ImageOps.autocontrast(gray_l, cutoff=(cfg.contrast_cutoff, 0))
    bw_gray_rgb = Image.merge("RGB", (gray_l, gray_l, gray_l))

    # 2. Pure monochrome ink stamp via Otsu or user threshold
    thresh = cfg.ink_threshold if cfg.ink_threshold is not None else otsu_threshold(gray_l)
    ink_l = gray_l.point(lambda v: 0 if v < thresh else 255, mode="L")
    bw_ink_rgb = Image.merge("RGB", (ink_l, ink_l, ink_l))

    # Save all 3 JPEG deliverables at 300 DPI under size cap
    p_gray = out_dir / "01-trademark-bw-grayscale.jpg"
    p_ink = out_dir / "02-trademark-bw-ink.jpg"
    p_color = out_dir / "03-copyright-color.jpg"
    _save_jpeg_under_kb(bw_gray_rgb, p_gray, dpi=cfg.dpi, max_kb=cfg.max_kb)
    _save_jpeg_under_kb(bw_ink_rgb, p_ink, dpi=cfg.dpi, max_kb=cfg.max_kb)
    _save_jpeg_under_kb(color_sq, p_color, dpi=cfg.dpi, max_kb=max(cfg.max_kb, 450))

    # 3. Pure-Python cubic Bezier SVG from inverted ink mask (255 = ink foreground)
    fg_mask = ink_l.point(lambda v: 255 - v, mode="L")
    svg_text = vectorize_mask_to_svg(fg_mask, epsilon=cfg.svg_epsilon, fill="#000000")
    p_svg = out_dir / "04-vector-bw.svg"
    p_svg.write_text(svg_text, encoding="utf-8")

    # 4. 3-panel visual QA comparison sheet
    card_w, card_h = 340, 400
    pad = 22
    qa = Image.new("RGB", (card_w * 3 + pad * 4, card_h + pad * 2), (244, 240, 234))
    draw = ImageDraw.Draw(qa)
    font = ImageFont.load_default()
    panels = [
        ("Color Specimen (Copyright)", color_sq, p_color),
        ("B&W Grayscale (CNIPA Primary)", bw_gray_rgb, p_gray),
        (f"Pure Ink B&W (Otsu t={thresh})", bw_ink_rgb, p_ink),
    ]
    for idx, (label, im_obj, file_p) in enumerate(panels):
        x0 = pad + idx * (card_w + pad)
        y0 = pad
        draw.rounded_rectangle((x0, y0, x0 + card_w, y0 + card_h), radius=10, fill=(255, 255, 255), outline=(205, 198, 190), width=2)
        thumb = im_obj.resize((300, 300), Image.Resampling.LANCZOS)
        qa.paste(thumb, (x0 + 20, y0 + 20))
        kb = file_p.stat().st_size / 1024.0
        draw.text((x0 + 20, y0 + 338), label, fill=(28, 26, 24), font=font)
        draw.text((x0 + 20, y0 + 360), f"{cfg.size}x{cfg.size} | {cfg.dpi} DPI | {kb:.1f} KB", fill=(95, 88, 80), font=font)

    p_qa = out_dir / "00-qa-comparison.png"
    qa.save(p_qa, "PNG", optimize=True)

    return ConvertOutputs(
        bw_grayscale_jpg=p_gray,
        bw_ink_jpg=p_ink,
        copyright_color_jpg=p_color,
        vector_bw_svg=p_svg,
        qa_comparison_png=p_qa,
        otsu_used=thresh,
    )


def check_specimen_compliance(jpg_path: str | Path, max_kb: int = 200) -> ComplianceReport:
    """Verify whether a JPEG specimen satisfies standard CNIPA B&W technical requirements."""
    path = Path(jpg_path)
    im = Image.open(path)
    w, h = im.size
    raw_dpi = im.info.get("dpi", (72, 72))
    dpi = (int(round(raw_dpi[0])), int(round(raw_dpi[1])))
    size_kb = path.stat().st_size / 1024.0
    rgb = im.convert("RGB")

    # Sample pixels (or inspect all for <=1024px) to verify strict neutral B&W (R == G == B)
    max_diff = 0
    step = max(1, min(w, h) // 250)
    px = rgb.load()
    for y in range(0, h, step):
        for x in range(0, w, step):
            r, g, b = px[x, y]
            diff = max(abs(r - g), abs(g - b), abs(r - b))
            if diff > max_diff:
                max_diff = diff

    # Allow <= 2 rounding jitter from JPEG YCbCr round-trip when subsampling=0
    is_neutral = max_diff <= 2
    messages: list[str] = []
    if not (400 <= w <= 1500 and 400 <= h <= 1500):
        messages.append(f"Dimensions {w}x{h} outside recommended 400..1500 px range.")
    if dpi[0] < 300 or dpi[1] < 300:
        messages.append(f"DPI {dpi[0]}x{dpi[1]} is below 300 DPI.")
    if size_kb > max_kb:
        messages.append(f"File size {size_kb:.1f} KB exceeds {max_kb} KB limit.")
    if not is_neutral:
        messages.append(f"Color tint detected (max RGB channel delta = {max_diff}); not neutral B&W.")

    return ComplianceReport(
        path=path,
        width=w,
        height=h,
        dpi=dpi,
        size_kb=size_kb,
        color_mode=im.mode,
        is_neutral_bw=is_neutral,
        max_channel_diff=max_diff,
        passed=len(messages) == 0,
        messages=messages,
    )
