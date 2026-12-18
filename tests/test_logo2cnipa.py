"""Automated tests for logo2cnipa."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw

from logo2cnipa.cli import main as cli_main
from logo2cnipa.core import check_specimen_compliance, convert_logo


def _make_sample_logo(path: Path) -> None:
    """Create a clean original geometric demo emblem (coral disc + charcoal origami bird)."""
    im = Image.new("RGBA", (800, 800), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    draw.ellipse((110, 110, 690, 690), fill=(223, 94, 40, 255))
    # Stylized geometric prism + star cutout
    draw.polygon([(210, 520), (410, 220), (610, 520)], fill=(255, 255, 255, 255))
    draw.polygon([(260, 495), (410, 275), (560, 495)], fill=(26, 24, 22, 255))
    draw.ellipse((375, 395, 445, 465), fill=(255, 255, 255, 255))
    im.save(path, "PNG")


class TestLogo2CNIPA(unittest.TestCase):
    def test_convert_and_compliance_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "logo.png"
            out_dir = Path(tmp) / "out"
            _make_sample_logo(src)

            outputs = convert_logo(src, out_dir)
            self.assertTrue(outputs.bw_grayscale_jpg.exists())
            self.assertTrue(outputs.bw_ink_jpg.exists())
            self.assertTrue(outputs.copyright_color_jpg.exists())
            self.assertTrue(outputs.vector_bw_svg.exists())
            self.assertTrue(outputs.qa_comparison_png.exists())

            svg_content = outputs.vector_bw_svg.read_text(encoding="utf-8")
            self.assertIn("<svg", svg_content)
            self.assertIn("<path d=\"M ", svg_content)

            # Both B&W trademark specimens must pass technical compliance
            rep_gray = check_specimen_compliance(outputs.bw_grayscale_jpg)
            self.assertTrue(rep_gray.passed, rep_gray.messages)
            self.assertEqual((rep_gray.width, rep_gray.height), (1000, 1000))
            self.assertEqual(rep_gray.dpi, (300, 300))
            self.assertLessEqual(rep_gray.size_kb, 200.0)
            self.assertTrue(rep_gray.is_neutral_bw)

            rep_ink = check_specimen_compliance(outputs.bw_ink_jpg)
            self.assertTrue(rep_ink.passed, rep_ink.messages)

            # Color copyright specimen should fail neutral B&W check!
            rep_color = check_specimen_compliance(outputs.copyright_color_jpg)
            self.assertFalse(rep_color.is_neutral_bw)
            self.assertFalse(rep_color.passed)

    def test_cli_convert_and_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "logo.png"
            out_dir = Path(tmp) / "pkg"
            _make_sample_logo(src)

            self.assertEqual(cli_main(["convert", str(src), "-o", str(out_dir)]), 0)
            self.assertEqual(cli_main(["check", str(out_dir / "01-trademark-bw-grayscale.jpg")]), 0)
            self.assertEqual(cli_main(["check", str(out_dir / "03-copyright-color.jpg")]), 1)


if __name__ == "__main__":
    unittest.main()
