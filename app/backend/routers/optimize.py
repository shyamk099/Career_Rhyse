from fastapi import APIRouter, HTTPException
from models.schemas import (
    BulletDiff,
    DiffReport,
    DownloadResume,
    OptimizationSignal,
    OptimizeRequest,
    OptimizeResponse,
    ResumeExperienceEntry,
    ResumeProjectEntry,
    ResumeSection,
    TruthValidationResult,
    TruthViolation,
    RemediationPlan,
    RemediationPhases,
    RemediationCapstone,
)
from services.ats_emulator import (
    emulate_ats_score,
    extract_bullets,
    generate_optimization_signals,
)
from services.optimizer import (
    generate_remediation_plans,
    run_optimization_loop,
)
import re

router = APIRouter()

SCORE_VERSION = "v2.0"


def _build_fallback_download_resume(source_text: str, optimized_resume: str, job_description: str) -> DownloadResume:
    from services.optimizer.rewriter import _extract_first_match, _extract_section_block, _extract_bullets_from_block
    text = optimized_resume or source_text
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    full_name = lines[0] if lines else "Candidate Name"
    headline = lines[1] if len(lines) > 1 and len(lines[1]) < 90 else _extract_first_match(r"(?i)(?:role|title|headline)\s*:\s*(.+)", text)
    summary_block = _extract_section_block(text, ["SUMMARY", "PROFESSIONAL SUMMARY", "PROFILE"])
    skills_block = _extract_section_block(text, ["CORE SKILLS", "SKILLS", "TECHNICAL SKILLS"])
    education_block = _extract_section_block(text, ["EDUCATION"])
    certification_block = _extract_section_block(text, ["CERTIFICATIONS", "CERTIFICATION"])
    project_block = _extract_section_block(text, ["PROJECTS", "KEY PROJECTS"])

    contact_line = "\n".join(lines[:5])

    return DownloadResume(
        full_name=full_name,
        headline=headline or _extract_first_match(r"(?i)([A-Za-z /&-]*(Engineer|Developer|Consultant|Manager|Analyst|Architect))", job_description),
        location=_extract_first_match(r"(?i)(?:location|address)\s*:\s*(.+)", contact_line),
        email=_extract_first_match(r"([A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,})", contact_line),
        phone=_extract_first_match(r"(\+?\d[\d\s\-\(\)]{7,}\d)", contact_line),
        linkedin=_extract_first_match(r"(linkedin\.com/[^\s]+)", contact_line),
        portfolio=_extract_first_match(r"((?:github\.com|gitlab\.com|portfolio|behance\.net|dribbble\.com)[^\s]*)", contact_line),
        summary=summary_block or (lines[2] if len(lines) > 2 and len(lines[2]) < 260 else ""),
        core_skills=[item.strip() for item in re.split(r",|\||\n", skills_block) if item.strip()][:14],
        experience=[],
        projects=[ResumeProjectEntry(name="Selected Projects", subtitle="", bullets=_extract_bullets_from_block(project_block))] if project_block else [],
        education=_extract_bullets_from_block(education_block) or ([education_block] if education_block else []),
        certifications=_extract_bullets_from_block(certification_block) or ([certification_block] if certification_block else []),
        additional_sections=[ResumeSection(title="Optimized Resume", items=[line for line in lines[2:18]])],
    )


def _coerce_download_resume(payload: dict, source_text: str, optimized_resume: str, job_description: str) -> DownloadResume:
    raw = payload.get("download_resume") or {}

    try:
        experience = [
            ResumeExperienceEntry(
                role_title=str(item.get("role_title", "")),
                company=str(item.get("company", "")),
                location=str(item.get("location", "")),
                date_range=str(item.get("date_range", "")),
                bullets=[str(bullet) for bullet in item.get("bullets", []) if str(bullet).strip()],
            )
            for item in raw.get("experience", [])
            if isinstance(item, dict)
        ]
        projects = [
            ResumeProjectEntry(
                name=str(item.get("name", "")),
                subtitle=str(item.get("subtitle", "")),
                bullets=[str(bullet) for bullet in item.get("bullets", []) if str(bullet).strip()],
            )
            for item in raw.get("projects", [])
            if isinstance(item, dict)
        ]
        additional_sections = [
            ResumeSection(
                title=str(item.get("title", "")),
                items=[str(section_item) for section_item in item.get("items", []) if str(section_item).strip()],
            )
            for item in raw.get("additional_sections", [])
            if isinstance(item, dict)
        ]

        download_resume = DownloadResume(
            full_name=str(raw.get("full_name", "")),
            headline=str(raw.get("headline", "")),
            location=str(raw.get("location", "")),
            email=str(raw.get("email", "")),
            phone=str(raw.get("phone", "")),
            linkedin=str(raw.get("linkedin", "")),
            portfolio=str(raw.get("portfolio", "")),
            summary=str(raw.get("summary", "")),
            core_skills=[str(skill) for skill in raw.get("core_skills", []) if str(skill).strip()],
            experience=experience,
            projects=projects,
            education=[str(item) for item in raw.get("education", []) if str(item).strip()],
            certifications=[str(item) for item in raw.get("certifications", []) if str(item).strip()],
            additional_sections=additional_sections,
        )

        if download_resume.full_name or download_resume.summary or download_resume.experience:
            return download_resume
    except Exception:
        pass

    return _build_fallback_download_resume(source_text, optimized_resume, job_description)


@router.post("/optimize", response_model=OptimizeResponse)
async def optimize_resume(request: OptimizeRequest):
    if not request.resume_text.strip():
        raise HTTPException(status_code=400, detail="Resume text cannot be empty.")
    if not request.job_description.strip():
        raise HTTPException(status_code=400, detail="Job description cannot be empty.")

    original_resume = request.resume_text

    # 1. Run initial ATS scoring to generate signals and remediation plans
    initial_score_data = emulate_ats_score(
        resume_text=original_resume,
        jd_text=request.job_description,
    )
    
    init_bullets = extract_bullets(original_resume) or [l.strip() for l in original_resume.split('\n') if len(l.strip()) > 30][:15]
    init_pillar1 = initial_score_data.get("ats_compatibility", {})
    init_pillar2 = initial_score_data.get("content_quality", {})
    init_jd_title = ""
    init_title_m = re.search(r'(?:role|title|position)\s*:\s*(.+)', request.job_description, re.I)
    if init_title_m:
        init_jd_title = init_title_m.group(1).strip()

    initial_signals = generate_optimization_signals(init_pillar1, init_pillar2, init_bullets, jd_title=init_jd_title)
    gap_signals = [s for s in initial_signals if s.get("type") == "GAP_FLAG"]
    
    # 2. Run Gap Remediation Engine once on initial GAP_FLAGs
    remediation_plans = generate_remediation_plans(gap_signals, original_resume, request.job_description)

    # 3. Run Optimization Loop (Rollback / Target 90+ engine)
    (
        final_resume,
        final_score,
        best_parsed_result,
        diff_history,
        final_validation,
        all_signals,
        iterations_used,
        score_before
    ) = run_optimization_loop(
        original_resume=original_resume,
        job_description=request.job_description,
        target_score=90,
        max_iterations=3
    )

    # ── Build cumulative diff report ─────────────────────────────────────────
    if diff_history:
        cumulative_diff = DiffReport(
            bullets_changed=[BulletDiff(**b) for b in diff_history[-1]["bullets_changed"]],
            keywords_added=diff_history[-1]["keywords_added"],
            keywords_flagged_not_added=diff_history[-1]["keywords_flagged_not_added"],
            structural_fixes_applied=diff_history[-1]["structural_fixes_applied"],
            score_before=score_before,
            score_after=final_score,
            score_delta=round(final_score - score_before, 1),
        )
    else:
        cumulative_diff = DiffReport(
            score_before=score_before,
            score_after=final_score,
            score_delta=0.0,
        )

    # ── Build truth validation result ────────────────────────────────────────
    truth_result = TruthValidationResult(
        status=final_validation.get("status", "APPROVED"),
        violations=[TruthViolation(**v) for v in final_validation.get("violations", [])],
    )

    # ── Build optimization signals list ─────────────────────────────────────
    signal_models = [
        OptimizationSignal(
            type=s.get("type", ""),
            target_keyword=s.get("target_keyword"),
            bullet_id=s.get("bullet_id"),
            original=s.get("original"),
            instruction=s.get("instruction", ""),
            evidence_bullet_id=s.get("evidence_bullet_id"),
            confidence=s.get("confidence"),
            missing_elements=s.get("missing_elements", []),
            issue=s.get("issue"),
        )
        for s in all_signals
    ]

    # ── Coerce download_resume ────────────────────────────────────────────────
    optimized_resume = best_parsed_result.get("optimized_resume", final_resume) if best_parsed_result else final_resume
    key_changes = best_parsed_result.get("key_changes", ["Resume rewritten using optimization signals"]) if best_parsed_result else ["Resume rewritten using optimization signals"]
    ats_score_estimate = int(best_parsed_result.get("ats_score_estimate", round(final_score))) if best_parsed_result else round(final_score)

    download_resume = (
        _coerce_download_resume(best_parsed_result, request.resume_text, optimized_resume, request.job_description)
        if best_parsed_result
        else _build_fallback_download_resume(request.resume_text, optimized_resume, request.job_description)
    )

    return OptimizeResponse(
        optimized_resume=optimized_resume,
        key_changes=key_changes,
        ats_score_estimate=ats_score_estimate,
        download_resume=download_resume,
        score_version=SCORE_VERSION,
        optimization_signals=signal_models,
        diff_report=cumulative_diff,
        truth_validation=truth_result,
        iterations_used=iterations_used,
        remediation_plans=remediation_plans,
    )
