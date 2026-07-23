"""
Education Normalizer Component for Phase 5.3.
"""

from typing import Tuple
from ..models.education import EducationIntelligence
from ..utils.logger import setup_logger

logger = setup_logger("RPI.EducationNormalizer")

class EducationNormalizer:
    """Normalizes institution names, degree titles, and specializations."""

    def normalize(self, edu_intel: EducationIntelligence) -> Tuple[EducationIntelligence, int]:
        norm_changes = 0
        for entry in edu_intel.education_entries:
            if entry.institution and entry.institution.value:
                entry.institution.normalized_value = entry.institution.value.strip().title()
                norm_changes += 1
            if entry.degree and entry.degree.value:
                entry.degree.normalized_value = entry.degree.value.strip()
                norm_changes += 1
            if entry.specialization and entry.specialization.value:
                entry.specialization.normalized_value = entry.specialization.value.strip().title()
                norm_changes += 1
        return edu_intel, norm_changes
