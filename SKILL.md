---
name: logo2cnipa
description: >-
  Convert any color or transparent logo into CNIPA-ready 300 DPI neutral B&W
  trademark JPG specimens (<200KB), copyright registration color JPGs, pure-Python
  Bezier vector SVGs, and side-by-side QA sheets with automated spec checks.
---

# logo2cnipa Agent Skill

Use this skill whenever a user needs to prepare clean black-and-white trademark filing specimens (non-color-specified, 1000×1000, 300 DPI, <200 KB) or vector SVG masters from an existing color logo locally.

## Workflow

1. **Install locally** (Pillow only, 100% offline, zero uploads):
   ```bash
   pip install -e .
   ```
2. **Convert the source logo**:
   ```bash
   logo2cnipa convert path/to/logo.png -o ./filing-assets
   ```
3. **Inspect `00-qa-comparison.png`** visually to confirm clear contrast in both `01-trademark-bw-grayscale.jpg` (retains tonal depth) and `02-trademark-bw-ink.jpg` (pure black/white stamp). Adjust `--threshold` if a light-colored element disappears in the pure-ink version.
4. **Verify technical specs before upload**:
   ```bash
   logo2cnipa check ./filing-assets/01-trademark-bw-grayscale.jpg
   ```

## Compliance Reminder
Always remind the user that this tool handles technical image formatting only and is not legal advice. Final filing requirements depend on the official trademark/copyright portal.
