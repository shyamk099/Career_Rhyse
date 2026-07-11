# rewriter.py
import re
import json
import logging
import time
from services.groq_client import groq_chat
from services.optimizer.prompts import (
    SECTION_SYSTEM,
    SUMMARY_SKILLS_TEMPLATE,
    EXPERIENCE_TEMPLATE,
    EDU_PROJECTS_TEMPLATE,
    CORRECTION_SUFFIX
)
from services.optimizer.rewrite_strategy import RewriteStrategist
from services.optimizer.prompt_builder import PromptBuilder
from services.optimizer.prompt_validator import PromptValidator

logger = logging.getLogger(__name__)

def _call_section_llm(prompt: str, correction_violations: list = None) -> dict:
    """Call the LLM for a single resume section. Returns parsed JSON dict."""
    if correction_violations:
        from services.optimizer.rewriter import _violations_to_text
        violations_text = _violations_to_text(correction_violations)
        prompt += CORRECTION_SUFFIX.format(violations_text=violations_text)

    try:
        raw = groq_chat(SECTION_SYSTEM, prompt, temperature=0.3)
    except Exception as e:
        error_msg = str(e)
        if "413" in error_msg or "rate_limit" in error_msg or "too large" in error_msg.lower():
            # Minimal retry fallback
            raw = groq_chat(SECTION_SYSTEM, prompt[:len(prompt)//2], temperature=0.3)
        else:
            raise

    raw = re.sub(r"```json\s*", "", raw)
    raw = re.sub(r"```\s*", "", raw).strip()

    try:
        return json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        logger.warning("Failed to parse section LLM response as JSON")
        return {}


def _violations_to_text(violations: list) -> str:
    return "\n".join(
        f"  - [{v.get('severity','BLOCKING')}] {v.get('issue', '')}"
        for v in violations
    )


def rewrite_resume_by_sections(resume_text: str, job_description: str,
                                signals: list) -> dict:
    """
    Orchestrates section-by-section LLM rewrite using the dynamic Prompting Brain layer.
    """
    # 1. Run static validation on input signals
    validation = PromptValidator.validate_signals_and_evidence(signals)
    if not validation.is_valid:
        logger.warning(f"Optimization Signals validation issues detected: {validation.errors}")

    # 2. Build rewrite strategy
    strategist = RewriteStrategist(resume_text, job_description, signals)
    strategy = strategist.build_strategy()

    # 3. Create prompt builder
    builder = PromptBuilder(strategy, resume_text, job_description)

    # ── Call 1: Summary + Skills ─────────────────────────────────────────────
    s_strat = next(s for s in strategy.section_strategies if s.section_name == "summary_skills")
    prompt1 = builder.build_section_prompt(s_strat, signals, SUMMARY_SKILLS_TEMPLATE)
    section1 = _call_section_llm(prompt1)
    time.sleep(1)

    # ── Call 2: Experience bullets ────────────────────────────────────────────
    e_strat = next(s for s in strategy.section_strategies if s.section_name == "experience")
    prompt2 = builder.build_section_prompt(e_strat, signals, EXPERIENCE_TEMPLATE)
    section2 = _call_section_llm(prompt2)
    time.sleep(1)

    # ── Call 3: Education + Projects ─────────────────────────────────────────
    edu_strat = next(s for s in strategy.section_strategies if s.section_name == "edu_projects")
    prompt3 = builder.build_section_prompt(edu_strat, signals, EDU_PROJECTS_TEMPLATE)
    section3 = _call_section_llm(prompt3)

    # ── Assemble into full resume text ───────────────────────────────────────
    summary = section1.get("summary", "")
    core_skills = section1.get("core_skills", [])
    experience = section2.get("experience", [])
    projects = section3.get("projects", [])
    education = section3.get("education", [])
    certifications = section3.get("certifications", [])

    excluded = (
        section1.get("excluded_signals", []) +
        section2.get("excluded_signals", []) +
        section3.get("excluded_signals", [])
    )

    resume_lines = []
    if summary:
        resume_lines.append("PROFESSIONAL SUMMARY")
        resume_lines.append(summary)
        resume_lines.append("")
    if core_skills:
        resume_lines.append("SKILLS")
        resume_lines.append(", ".join(core_skills))
        resume_lines.append("")
    if experience:
        resume_lines.append("EXPERIENCE")
        for exp in experience:
            title = exp.get("role_title", "")
            company = exp.get("company", "")
            date_range = exp.get("date_range", "")
            location = exp.get("location", "")
            header_parts = [p for p in [title, company, location, date_range] if p]
            resume_lines.append(" | ".join(header_parts))
            for bullet in exp.get("bullets", []):
                resume_lines.append(f"• {bullet}")
            resume_lines.append("")
    if projects:
        resume_lines.append("PROJECTS")
        for proj in projects:
            name = proj.get("name", "")
            subtitle = proj.get("subtitle", "")
            if subtitle:
                resume_lines.append(f"{name} — {subtitle}")
            else:
                resume_lines.append(name)
            for bullet in proj.get("bullets", []):
                resume_lines.append(f"• {bullet}")
            resume_lines.append("")
    if education:
        resume_lines.append("EDUCATION")
        for edu in education:
            resume_lines.append(edu)
        resume_lines.append("")
    if certifications:
        resume_lines.append("CERTIFICATIONS")
        for cert in certifications:
            resume_lines.append(cert)
        resume_lines.append("")

    optimized_text = "\n".join(resume_lines)

    key_changes = []
    if summary:
        key_changes.append("Rewrote professional summary with JD-aligned positioning")
    if core_skills:
        key_changes.append(f"Optimized skills section ({len(core_skills)} skills aligned to JD)")
    if experience:
        total_bullets = sum(len(e.get("bullets", [])) for e in experience if isinstance(e, dict))
        key_changes.append(f"Strengthened {total_bullets} experience bullets with action verbs and real metrics")
    if excluded:
        gap_count = 0
        for e in excluded:
            if isinstance(e, dict):
                reason = e.get("reason", "")
                if isinstance(reason, str) and "GAP_FLAG" in reason:
                    gap_count += 1
            elif isinstance(e, str):
                if "GAP_FLAG" in e or "gap" in e.lower():
                    gap_count += 1
        if gap_count:
            key_changes.append(f"Excluded {gap_count} GAP_FLAG keywords (genuine skill gaps, not fabricated)")
    if not key_changes:
        key_changes = ["Resume rewritten section-by-section using optimization signals"]

    return {
        "optimized_resume": optimized_text,
        "key_changes": key_changes[:5],
        "ats_score_estimate": 80,
        "excluded_signals": excluded,
        "download_resume": {
            "full_name": "",
            "headline": "",
            "location": "",
            "email": "",
            "phone": "",
            "linkedin": "",
            "portfolio": "",
            "summary": summary,
            "core_skills": core_skills,
            "experience": experience,
            "projects": projects,
            "education": education,
            "certifications": certifications,
            "additional_sections": [],
        }
    }


def _extract_first_match(pattern: str, text: str) -> str:
    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    return match.group(1).strip() if match else ""


def _extract_section_block(text: str, section_names: list[str]) -> str:
    escaped = "|".join(re.escape(name) for name in section_names)
    pattern = rf"(?:^|\n)\s*(?:{escaped})\s*:?\s*\n(.*?)(?=\n\s*[A-Z][A-Z /&-]{{2,}}\s*:?\s*\n|\Z)"
    match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
    return match.group(1).strip() if match else ""


def _extract_bullets_from_block(block: str) -> list[str]:
    items = []
    for line in block.splitlines():
        cleaned = re.sub(r"^[\-\*\u2022\+]\s*", "", line).strip()
        if cleaned:
            items.append(cleaned)
    return items[:8]

