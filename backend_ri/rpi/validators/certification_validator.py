"""
Certification Validator Component for Phase 5.6.
"""

from typing import Dict, Any, List
from ..models.certification import CertificationIntelligence
from ..utils.logger import setup_logger

logger = setup_logger("RPI.CertificationValidator")

class CertificationValidator:
    """Validates certification entries and generates non-blocking warnings."""

    def validate(self, cert_intel: CertificationIntelligence) -> Dict[str, Any]:
        warnings: List[str] = []
        for idx, entry in enumerate(cert_intel.certifications, start=1):
            if not entry.certification_name:
                warnings.append(f"Certification Entry #{idx} missing title")
            if not entry.issuing_organization:
                warnings.append(f"Certification Entry #{idx} missing issuing organization")

        return {
            "is_valid": len(warnings) == 0,
            "certification_count": len(cert_intel.certifications),
            "warnings": warnings,
        }
