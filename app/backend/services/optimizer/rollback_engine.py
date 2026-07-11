# rollback_engine.py
import re
import logging
from services.ats_emulator import (
    emulate_ats_score,
    extract_bullets,
    generate_optimization_signals,
    generate_diff_report,
    truth_validate,
)
from services.optimizer.rewriter import rewrite_resume_by_sections

logger = logging.getLogger(__name__)

def run_optimization_loop(
    original_resume: str,
    job_description: str,
    target_score: int = 90,
    max_iterations: int = 3,
) -> tuple:
    """
    Executes the Convergence Loop.
    Feeds the new rewritten resume as input for the next iteration.
    Rolls back if an iteration regresses the score, tracking the overall best.
    """
    current_resume = original_resume
    diff_history = []
    final_validation = {"status": "APPROVED", "violations": []}
    all_signals = []
    iterations_used = 0

    best_resume = current_resume
    best_score = 0.0
    best_parsed_result = {}

    # 1. Score the initial resume
    initial_score_data = emulate_ats_score(
        resume_text=current_resume,
        jd_text=job_description,
    )
    score_before = initial_score_data["overall_score"]
    best_score = score_before

    logger.info(f"[RollbackEngine] Initial score: {score_before}")

    for iteration in range(max_iterations):
        iterations_used = iteration + 1
        logger.info(f"[RollbackEngine] Iteration {iterations_used}/{max_iterations}")

        # Re-score current state
        score_data = emulate_ats_score(
            resume_text=current_resume,
            jd_text=job_description,
        )
        current_score = score_data["overall_score"]

        if current_score >= target_score:
            logger.info(f"[RollbackEngine] Target reached ({current_score} >= {target_score})")
            if current_score > best_score:
                best_score = current_score
                best_resume = current_resume
            break

        # Generate signals
        bullets = extract_bullets(current_resume) or [l.strip() for l in current_resume.split('\n') if len(l.strip()) > 30][:15]
        pillar1 = score_data.get("ats_compatibility", {})
        pillar2 = score_data.get("content_quality", {})
        jd_title = ""
        title_m = re.search(r'(?:role|title|position)\s*:\s*(.+)', job_description, re.I)
        if title_m:
            jd_title = title_m.group(1).strip()

        signals = generate_optimization_signals(pillar1, pillar2, bullets, jd_title=jd_title)
        all_signals = signals

        if not signals:
            logger.info("[RollbackEngine] No optimization signals, stopping.")
            break

        # Section rewrite
        parsed = rewrite_resume_by_sections(current_resume, job_description, signals)
        rewritten_resume = parsed.get("optimized_resume", current_resume)

        # Truth validate against ORIGINAL resume
        validation = truth_validate(original_resume, rewritten_resume, signals)
        final_validation = validation

        if validation["status"] == "REJECTED":
            logger.warning(f"[RollbackEngine] Rejected by Truth Validation Gate.")
            continue

        # Re-score post-rewrite
        new_score_data = emulate_ats_score(
            resume_text=rewritten_resume,
            jd_text=job_description,
        )
        new_score = new_score_data["overall_score"]
        logger.info(f"[RollbackEngine] Iteration score: {new_score}")

        # Rollback check
        if new_score <= current_score:
            logger.info("[RollbackEngine] Score regressed or equal. Skipping update.")
            continue

        # Accept this iteration's updates
        current_resume = rewritten_resume
        current_score = new_score
        best_parsed_result = parsed

        # Diff calculation
        rewritten_bullets = extract_bullets(rewritten_resume) or [l.strip() for l in rewritten_resume.split('\n') if len(l.strip()) > 30][:15]
        diff = generate_diff_report(bullets, rewritten_bullets, signals, current_score, new_score)
        diff_history.append(diff)

        if new_score > best_score:
            best_score = new_score
            best_resume = rewritten_resume

        if new_score >= target_score:
            break

    return best_resume, best_score, best_parsed_result, diff_history, final_validation, all_signals, iterations_used, score_before
