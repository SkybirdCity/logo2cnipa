"""logo2cnipa: Convert logos to CNIPA-ready B&W trademark JPGs, copyright samples, and clean SVGs."""

from .core import (
    ComplianceReport,
    ConvertConfig,
    ConvertOutputs,
    check_specimen_compliance,
    convert_logo,
    otsu_threshold,
    vectorize_mask_to_svg,
)

__all__ = [
    "ComplianceReport",
    "ConvertConfig",
    "ConvertOutputs",
    "check_specimen_compliance",
    "convert_logo",
    "otsu_threshold",
    "vectorize_mask_to_svg",
]
__version__ = "0.1.0"
