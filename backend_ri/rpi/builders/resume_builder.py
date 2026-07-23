"""
Resume Builder Component.
"""

from typing import Dict, Any
from ..interfaces.builder import IBuilder
from ..models.resume import Resume
from ..models.metadata import ResumeMetadata
from ..models.candidate import Candidate
from ..models.summary import Summary
from ..models.career import Career
from ..models.intelligence import ResumeIntelligence
from ..models.ats_metadata import ATSMetadata
from ..models.confidence import Confidence
from ..models.parser_metadata import ParserMetadata
from ..utils.logger import setup_logger

logger = setup_logger("RPI.ResumeBuilder")

class ResumeBuilder(IBuilder):
    """Assembles all parsed components into a unified Resume object."""

    def build(self, parsed_components: Dict[str, Any]) -> Resume:
        """Assembles components into canonical Resume model instance."""
        logger.debug("ResumeBuilder building Resume model instance")
        return Resume(
            metadata=parsed_components.get("metadata", ResumeMetadata()),
            candidate=parsed_components.get("candidate", Candidate()),
            summary=parsed_components.get("summary", Summary()),
            experience=parsed_components.get("experience", []),
            education=parsed_components.get("education", []),
            projects=parsed_components.get("projects", []),
            skills=parsed_components.get("skills", []),
            certifications=parsed_components.get("certifications", []),
            career=parsed_components.get("career", Career()),
            resume_intelligence=parsed_components.get("resume_intelligence", ResumeIntelligence()),
            ats_metadata=parsed_components.get("ats_metadata", ATSMetadata()),
            confidence=parsed_components.get("confidence", Confidence()),
            parser_metadata=parsed_components.get("parser_metadata", ParserMetadata()),
        )
