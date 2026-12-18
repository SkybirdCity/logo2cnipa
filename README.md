# logo2cnipa

**Convert any color or transparent logo into CNIPA-ready 300 DPI neutral B&W trademark JPGs (`<200 KB`), copyright color samples, and pure-Python cubic Bezier SVGs — 100% local.**

English | [简体中文](README.zh-CN.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](pyproject.toml)
[![Local-First](https://img.shields.io/badge/Privacy-100%25%20Offline-2ea44f.svg)](#)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-SKILL.md-orange.svg)](SKILL.md)

---

## Why Use This?

Filing a non-color-specified (black-and-white) graphic trademark gives you the freedom to use your logo in any brand color later, instead of locking you into one palette. Preparing compliant specimens manually is tedious because filing portals strictly check resolution (`400–1500 px`), `300 DPI`, file size (`<200 KB`), and strict neutral B&W (`R == G == B`).

**logo2cnipa** produces the entire asset pack locally with a single command (Pillow only, zero cloud upload, zero external `potrace`/`inkscape` binaries):

![logo2cnipa 3-Panel QA Comparison](assets/demo-qa-comparison.png)

---

## What One Command Generates

Running `logo2cnipa convert logo.png -o ./out` produces:

1. **`01-trademark-bw-grayscale.jpg`** — `1000×1000`, `300 DPI`, `<200 KB`, strict neutral grayscale (`R == G == B`, tonal depth preserved).
2. **`02-trademark-bw-ink.jpg`** — `1000×1000`, `300 DPI`, `<200 KB`, pure black-and-white stamp via automatic Otsu thresholding (or manual `--threshold`).
3. **`03-copyright-color.jpg`** — `1000×1000`, `300 DPI`, clean white-background color specimen for copyright registration.
4. **`04-vector-bw.svg`** — Editable vector SVG extracted using pure-Python Marching-Squares + Ramer-Douglas-Peucker + corner-preserving cubic Bezier curves.
5. **`00-qa-comparison.png`** — Side-by-side 3-panel visual QA sheet showing dimensions, DPI, and file size.

---

## Quick Start

```bash
git clone https://github.com/SkybirdCity/logo2cnipa.git
cd logo2cnipa
pip install -e .
```

### Convert a Logo

```bash
logo2cnipa convert assets/demo-logo.png -o ./out
```

### Verify Technical Compliance Before Upload

```bash
logo2cnipa check ./out/01-trademark-bw-grayscale.jpg
```

Checks resolution (`400..1500 px`), `>= 300 DPI`, file size (`<= 200 KB`), and strict neutral B&W channel neutrality (`max |R-G|, |G-B|`).

### Run Tests

```bash
python3 -m unittest discover -s tests -v
```

---

## Disclaimer

This tool performs **local technical image formatting and specification checking only**. It does not provide legal advice, trademark search clearance, or agency representation. Always verify the latest submission rules on the official trademark or copyright filing portal.

---

## License

MIT License © [Skybird City](https://skybirdcity.com)
