# confidence_engine.py
from dataclasses import dataclass
from services.optimizer.evidence_engine import EvidenceEngine

@dataclass
class SignalConfidence:
    target_keyword: str
    confidence_score: float
    confidence_label: str               # "HIGH" | "MEDIUM" | "UNSAFE"
    verification_method: str            # "DIRECT" | "SEMANTIC_EQUIVALENT" | "NONE"
    is_safe_to_rewrite: bool

class ConfidenceEngine:
    """
    Safety gate evaluating the grounding validity of recommendations before re-scoring loops.
    """
    def __init__(self, evidence_engine: EvidenceEngine):
        self.evidence_engine = evidence_engine

    def assess_confidence(self, target_keyword: str) -> SignalConfidence:
        match = self.evidence_engine.evaluate(target_keyword)
        if not match.supported:
            return SignalConfidence(
                target_keyword=target_keyword,
                confidence_score=0.0,
                confidence_label="UNSAFE",
                verification_method="NONE",
                is_safe_to_rewrite=False
            )
            
        best_score = match.confidence
        method = "DIRECT" if best_score >= 0.9 else "SEMANTIC_EQUIVALENT"
        label = "HIGH" if best_score >= 0.9 else "MEDIUM"
        
        return SignalConfidence(
            target_keyword=target_keyword,
            confidence_score=best_score,
            confidence_label=label,
            verification_method=method,
            is_safe_to_rewrite=best_score >= 0.7
        )
