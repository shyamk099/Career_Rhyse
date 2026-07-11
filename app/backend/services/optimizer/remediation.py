# remediation.py
import json
import re
import logging
from models.schemas import RemediationPlan, RemediationPhases, RemediationCapstone
from services.groq_client import groq_chat
from services.optimizer.prompts import REMEDIATION_SYSTEM, REMEDIATION_TEMPLATE

logger = logging.getLogger(__name__)

def generate_remediation_plans(gap_signals: list, resume_text: str, job_description: str) -> list:
    """Invokes LLM to generate prep plans for each GAP_FLAG skill."""
    if not gap_signals:
        return []
        
    gap_skills_info = "\n".join(
        f"- {s.get('target_keyword')}: {s.get('instruction')}" 
        for s in gap_signals 
        if s.get('target_keyword')
    )
    if not gap_skills_info:
        return []
        
    prompt = REMEDIATION_TEMPLATE.format(
        gap_skills_info=gap_skills_info,
        resume_text=resume_text[:2000],
        job_description=job_description[:1000]
    )
    
    try:
        raw = groq_chat(REMEDIATION_SYSTEM, prompt, temperature=0.3)
        
        # Regex to match the outermost JSON curly braces
        json_match = re.search(r'\{.*\}', raw, re.DOTALL)
        if json_match:
            raw_clean = json_match.group(0)
        else:
            raw_clean = raw
            
        data = json.loads(raw_clean)
        raw_plans = data.get("remediation_plans", [])
        
        remediation_plans = []
        for plan in raw_plans:
            phases_raw = plan.get("phases") or {}
            capstone_raw = plan.get("capstone_project") or {}
            
            remediation_plans.append(
                RemediationPlan(
                    skill=str(plan.get("skill", "")),
                    priority_weight=float(plan.get("priority_weight", 1.0)),
                    transfer_basis=[str(tb) for tb in plan.get("transfer_basis", [])],
                    phases=RemediationPhases(
                        phase_1_fundamentals=str(phases_raw.get("phase_1_fundamentals", "")),
                        phase_2_hands_on=str(phases_raw.get("phase_2_hands_on", "")),
                        phase_3_capstone=str(phases_raw.get("phase_3_capstone", "")),
                        phase_4_evidence=str(phases_raw.get("phase_4_evidence", ""))
                    ),
                    capstone_project=RemediationCapstone(
                        description=str(capstone_raw.get("description", "")),
                        reused_pattern_from=str(capstone_raw.get("reused_pattern_from", "")),
                        deliverable=str(capstone_raw.get("deliverable", ""))
                    ),
                    draft_resume_bullet_after_completion=str(plan.get("draft_resume_bullet_after_completion", ""))
                )
            )
        return remediation_plans
    except Exception as e:
        logger.warning(f"Failed to generate remediation plans: {str(e)}")
        return []
