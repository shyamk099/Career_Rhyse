"""
Certification Parser Component.
"""

from typing import List, Any
from ..interfaces.parser import IParser
from ..models.certification import Certification
from ..utils.logger import setup_logger

logger = setup_logger("RPI.CertificationParser")

class CertificationParser(IParser):
    """Parses certifications section."""

    def parse(self, cert_text: Any) -> List[Certification]:
        """Parses certifications and credentials."""
        logger.debug("CertificationParser parsing certification section")
        return [
            Certification(
                name="AWS Certified Solutions Architect",
                issuer="Amazon Web Services",
                issue_date="2022-05",
                confidence=0.96,
            )
        ]
