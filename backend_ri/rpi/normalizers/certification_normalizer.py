"""
Certification Normalizer Component for Phase 5.6.
"""

from typing import Tuple
from ..models.certification import CertificationIntelligence
from ..utils.logger import setup_logger

logger = setup_logger("RPI.CertificationNormalizer")

class CertificationNormalizer:
    """Normalizes certification names and issuing organizations."""

    def normalize(self, cert_intel: CertificationIntelligence) -> Tuple[CertificationIntelligence, int]:
        norm_changes = 0
        for entry in cert_intel.certifications:
            if entry.certification_name and entry.certification_name.value:
                entry.normalized_name = entry.certification_name.value.strip().title()
                norm_changes += 1
        return cert_intel, norm_changes
