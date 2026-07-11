# prompt_validator.py
import json
import logging
from typing import List
from pydantic import BaseModel

logger = logging.getLogger(__name__)

class ValidationResult(BaseModel):
    is_valid: bool
    errors: List[str] = []
    warnings: List[str] = []

class PromptValidator:
    """
    Validates logical correctness, checks for instructions conflict,
    and runs static post-parsing checks on LLM results.
    """
    @staticmethod
    def validate_signals_and_evidence(signals: List[dict]) -> ValidationResult:
        errors = []
        warnings = []
        
        # Check 1: Conflict detection - same keyword cannot be both GAP_FLAG and REPHRASE
        gap_keywords = {s.get("target_keyword").lower() for s in signals if s.get("type") == "GAP_FLAG" and s.get("target_keyword")}
        rephrase_keywords = {s.get("target_keyword").lower() for s in signals if s.get("type") == "REPHRASE" and s.get("target_keyword")}
        
        conflicts = gap_keywords.intersection(rephrase_keywords)
        for kw in conflicts:
            errors.append(f"Conflict: Keyword '{kw}' is marked both as GAP_FLAG (exclude) and REPHRASE (include).")
            
        # Check 2: Missing target keyword checks
        for s in signals:
            if s.get("type") in ("GAP_FLAG", "REPHRASE", "TITLE_ALIGNMENT") and not s.get("target_keyword"):
                warnings.append(f"Signal type '{s.get('type')}' has no target_keyword defined.")
                
        is_valid = len(errors) == 0
        return ValidationResult(is_valid=is_valid, errors=errors, warnings=warnings)

    @staticmethod
    def validate_json_contract(raw_response_text: str) -> bool:
        """Helper to check if LLM returned clean parsable JSON."""
        try:
            json.loads(raw_response_text)
            return True
        except ValueError:
            return False
