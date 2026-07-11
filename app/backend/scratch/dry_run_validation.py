# dry_run_validation.py
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from services.optimizer.semantic_matcher import SemanticMatcher
from services.optimizer.keyword_intelligence import KeywordIntelligence
from services.optimizer.evidence_engine import EvidenceEngine
from services.optimizer.section_ranker import SectionRanker
from services.optimizer.confidence_engine import ConfidenceEngine
from services.optimizer.optimization_planner import OptimizationPlanner
from services.optimizer.optimization_memory import OptimizationMemory, IterationRecord
from services.optimizer.ats_feedback_engine import AtsFeedbackEngine
from services.optimizer.rewrite_strategy import RewriteStrategist
from services.optimizer.prompt_builder import PromptBuilder
from services.optimizer.prompt_validator import PromptValidator

def run_dry_run():
    print("=== STARTING ARCHITECTURE DRY RUN ===")
    
    resume_text = """
    Jane Doe - Data Engineer
    Skills: SQL, BigQuery, Python, Spark
    Experience:
    - Built enterprise data warehouses using Google BigQuery, processing 50TB of logs.
    - Wrote ETL pipelines in PySpark for cloud streaming ingestion.
    """
    
    job_description = """
    We are looking for a Cloud Data Engineer with expertise in Snowflake data lakes.
    Must have hands-on experience in Spark streaming and building scalable data warehouses.
    """
    
    mock_signals = [
        {"type": "REPHRASE", "target_keyword": "Snowflake", "instruction": "Reframe using Snowflake as category label"},
        {"type": "GAP_FLAG", "target_keyword": "Java", "instruction": "No evidence of Java found"},
        {"type": "STRENGTHEN_BULLET", "target_keyword": "Spark", "instruction": "Improve action verbs for Spark"}
    ]
    
    mock_score_data = {
        "overall_score": 72.0,
        "ats_compatibility": {
            "score": 75.0,
            "keyword_score": 68.0
        },
        "content_quality": {
            "score": 68.0,
            "action_verb_score": 70.0
        }
    }

    # 1. Semantic Matcher
    print("\n[Step 1] Semantic Matcher checking families...")
    matcher = SemanticMatcher()
    equivs = matcher.find_equivalent_tools("Snowflake")
    print(f"  -> Equivalents for Snowflake: {[r.source_keyword for r in equivs]}")

    # 2. Keyword Intelligence
    print("\n[Step 2] Keyword Intelligence analyzing density...")
    ki = KeywordIntelligence(resume_text, job_description)
    metrics = ki.analyze_keywords(["Snowflake", "Spark", "Java"])
    print(f"  -> Snowflake density: {metrics['Snowflake'].density}%")

    # 3. Evidence Engine
    print("\n[Step 3] Evidence Engine scanning original text...")
    ee = EvidenceEngine(
        resume_bullets=["Built enterprise data warehouses using Google BigQuery", "Wrote ETL pipelines in PySpark"],
        semantic_matcher=matcher
    )
    evidence = ee.harvest_evidence("Snowflake")
    print(f"  -> Evidence found: {evidence.has_evidence} (items: {len(evidence.evidence_items)})")

    # 4. Section Ranker
    print("\n[Step 4] Section Ranker evaluating gains...")
    ranker = SectionRanker(mock_score_data["ats_compatibility"], mock_score_data["content_quality"])
    ranks = ranker.evaluate_sections()
    print(f"  -> Top rank: {ranks[0].section_name} (potential gain: {ranks[0].potential_gain})")

    # 5. Confidence Engine
    print("\n[Step 5] Confidence Engine evaluating risk...")
    ce = ConfidenceEngine(ee)
    confidence = ce.assess_confidence("Snowflake")
    print(f"  -> Snowflake rewrite safe: {confidence.is_safe_to_rewrite} (score: {confidence.confidence_score})")

    # 6. Optimization Planner
    print("\n[Step 6] Optimization Planner building blueprint...")
    planner = OptimizationPlanner(ranker, ce, ki)
    plan = planner.generate_plan(mock_signals, ["Built enterprise data warehouses using Google BigQuery"])
    print(f"  -> Expected overall score post-plan: {plan.overall_potential_score}")

    # 7. Prompt Validation
    print("\n[Step 7] Prompt Validator scanning conflicts...")
    val_res = PromptValidator.validate_signals_and_evidence(mock_signals)
    print(f"  -> Prompt safe: {val_res.is_valid} (errors: {val_res.errors})")

    # 8. Feedback Engine
    print("\n[Step 8] Feedback Engine processing raw score...")
    fe = AtsFeedbackEngine()
    report = fe.analyze_score_output(mock_score_data)
    print(f"  -> Actionable gaps: {len(report.gaps)}")

    # 9. Memory Tracking
    print("\n[Step 9] Optimization Memory recording iteration...")
    memory = OptimizationMemory()
    memory.record_iteration(
        IterationRecord(
            iteration_index=1,
            resume_text=resume_text,
            overall_score=72.0,
            pillar_scores={"ats_compatibility": 75.0, "content_quality": 68.0},
            signals_applied=mock_signals
        )
    )
    print(f"  -> Recorded iterations: {len(memory.history)}")
    
    print("\n=== DRY RUN VALIDATION SUCCESSFUL ===")

if __name__ == "__main__":
    run_dry_run()
