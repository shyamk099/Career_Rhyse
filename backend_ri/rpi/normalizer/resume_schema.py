"""
Canonical Resume JSON Schema validator.
"""

from typing import Dict, Any

class ResumeSchemaValidator:
    """Validates output dict against canonical Resume JSON specification."""

    @staticmethod
    def validate_schema(resume_dict: Dict[str, Any]) -> bool:
        """Validates mandatory schema keys."""
        required_keys = [
            "metadata", "candidate", "summary", "experience", "education",
            "projects", "skills", "certifications", "achievements", "languages",
            "publications", "awards", "career", "resume_intelligence",
            "ats_metadata", "confidence", "parser_metadata"
        ]
        return all(key in resume_dict for key in required_keys)
